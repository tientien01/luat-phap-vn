"""The check every `finish` passes before the agent answers (SPEC §17.3).

A number in the answer must come from a violation record the run looked up
(`rows`) or from the total of those rows; a citation must be a provision some
tool of this run returned. The check reads the run's evidence, never the
message history, so trimming what the model sees cannot weaken it. Records
are resolved at their own dates, so a comparison across periods checks too.
"""

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from luatgt.agent.envelope import Envelope
from luatgt.agent.tools import (
    FinishArgs,
    ToolContext,
    _resolve,
    _total_points,
    _vnd,
    violation_id,
)
from luatgt.generation import Passage
from luatgt.generation.citations import REFUSAL, parse_citations
from luatgt.generation.numbers import parse_amounts
from luatgt.generation.prompts import VEHICLES, cite
from luatgt.generation.verify import Check, verify
from luatgt.ingest.extract import Violation

_NO_CITATION = "câu trả lời không có trích dẫn nào"
# a sentence ends at a newline or a "." outside a number ("4.000.000")
_SENTENCE_END = re.compile(r"\n|(?<!\d)\.|\.(?!\d)")
# "tổng trọng lượng/tải/khối lượng" is a vehicle's gross weight, not a total
_TOTAL_WORD = re.compile(r"\btổng\b(?!\s+(?:trọng|tải|khối))", re.IGNORECASE)


RECORD_TOOLS = ("lookup_violation", "compare_periods")  # tools that give result_ids


@dataclass
class Evidence:
    """What the tools of one run returned."""

    result_ids: set[str] = field(default_factory=set)  # from RECORD_TOOLS
    provision_ids: set[str] = field(default_factory=set)  # from any tool

    def add(self, name: str, env: Envelope) -> None:
        self.provision_ids |= {p.provision_id for p in env.provenance}
        data: Any = env.data
        if not isinstance(data, dict):
            return
        for item in data.get("results") or []:
            if not isinstance(item, dict):
                continue
            self.provision_ids |= set(item.get("provision_ids") or [])
            for cand in item.get("candidates") or []:
                if not isinstance(cand, dict):
                    continue
                if name in RECORD_TOOLS and cand.get("result_id"):
                    self.result_ids.add(cand["result_id"])
                if cand.get("provision_id"):
                    self.provision_ids.add(cand["provision_id"])
        if name == "get_provision" and data.get("provision_id"):
            self.provision_ids.add(data["provision_id"])


def shared_day(records: Sequence[Violation]) -> date | None:
    """The first day every record is valid on, or None when their validity
    intervals do not overlap (rows from different periods)."""
    if not records:
        return None
    start = max(r.valid_from for r in records)
    ends = [r.valid_to for r in records if r.valid_to is not None]
    return start if not ends or start < min(ends) else None


def total_day(records: Sequence[Violation]) -> date | None:
    """The day to total these rows at, or None when they are not one
    offender's violations: different periods, or different vehicle types (rows
    listed per vehicle are alternatives, not fines added together)."""
    vehicles = {r.vehicle_type for r in records if r.vehicle_type is not None}
    return shared_day(records) if len(vehicles) <= 1 else None


def _total_passage(records: Sequence[Violation]) -> Passage | None:
    """The total compute_total_fine gives for these rows, as a source text."""
    day = total_day(records)
    if len(records) < 2 or day is None:
        return None
    fine_min = sum(r.fine_min or 0 for r in records)
    fine_max = sum(r.fine_max or 0 for r in records)
    total = f"Tổng: {_vnd(fine_min)} đồng đến {_vnd(fine_max)} đồng"
    if (points := _total_points(records, day)) is not None:
        total += f", trừ {points} điểm"
    ids = tuple(dict.fromkeys(r.provision_id for r in records))
    return Passage(total + ".", ids[0].partition("#")[0], ids)


def with_total_points(text: str, fine_max: int, points: int | None) -> str:
    """The answer with the computed total points stated (§17.3): models often
    give the total fine and leave the points out. Nothing is added when no
    points are deducted, when the text gives no total fine (a violation without
    a match, or alternatives: US-10 AC3), or when a sentence about the total
    already gives these points and no others."""
    if not points or fine_max not in parse_amounts(text).vnd:
        return text
    for s in _SENTENCE_END.split(unicodedata.normalize("NFC", text)):
        if _TOTAL_WORD.search(s) and parse_amounts(s).points == {points}:
            return text
    return (
        f"{text.rstrip()}\n\nTổng điểm giấy phép lái xe bị trừ: {points} điểm "
        "(chỉ trừ theo vi phạm có mức trừ điểm cao nhất)."
    )


def _row_line(r: Violation) -> str:
    bits = [r.behavior_text.strip().rstrip(".;")]
    if r.vehicle_type in VEHICLES:
        bits[0] += f" ({VEHICLES[r.vehicle_type]})"
    if r.fine_min is not None and r.fine_max is not None:
        fine = f"phạt tiền từ {_vnd(r.fine_min)} đồng đến {_vnd(r.fine_max)} đồng"
    else:
        fine = "không có mức phạt tiền cho cá nhân"
    if r.points_deducted:
        fine += f", trừ {r.points_deducted} điểm giấy phép lái xe"
    if r.suspension_min_months is not None:
        fine += (
            ", tước quyền sử dụng giấy phép lái xe từ "
            f"{r.suspension_min_months} tháng đến {r.suspension_max_months} tháng"
        )
    until = f"đến trước {r.valid_to:%d/%m/%Y}" if r.valid_to else "đến nay"
    return f"- {bits[0]}: {fine}; áp dụng từ {r.valid_from:%d/%m/%Y} {until}, theo {cite(r.provision_id)}."


def with_row_lines(text: str, records: Sequence[Violation]) -> str:
    """The full answer (§9): the prose plus one line per row whose fine the
    prose leaves out. The UI shows those rows as a table or list instead; the
    evaluation and other API clients read them here."""
    if len(records) < 2:
        return text
    stated = parse_amounts(text).vnd
    cited = parse_citations(text)
    lines = [
        _row_line(r)
        for r in records
        if not (
            {r.fine_min, r.fine_max} <= stated
            if r.fine_min is not None and r.fine_max is not None
            else r.provision_id in cited
        )
    ]
    return "\n".join([text.rstrip() + "\n", *lines]) if lines else text


def citation_ids(citations: Sequence[str]) -> tuple[list[str], list[str]]:
    """Provision ids for `finish.citations`: an id as is, readable citation
    text ("điểm c khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP") parsed to its id;
    text that names no provision is returned apart, to be rejected."""
    ids: list[str] = []
    unread: list[str] = []
    for c in citations:
        found = [c] if "#" in c else parse_citations(c)
        if not found:
            unread.append(c)
        ids += found
    return list(dict.fromkeys(ids)), unread


def finish_records(ctx: ToolContext, args: FinishArgs) -> list[Violation]:
    return [r for rid in dict.fromkeys(args.rows) if (r := _resolve(ctx, rid))]


def check_finish(ctx: ToolContext, args: FinishArgs, seen: Evidence) -> Check:
    problems: list[str] = []
    records: list[Violation] = []
    if len(set(args.rows)) != len(args.rows):
        problems.append("một result_id xuất hiện hai lần trong rows")
    for rid in dict.fromkeys(args.rows):
        if rid not in seen.result_ids:
            problems.append(f"result_id {rid} không do lookup_violation trả về")
            continue
        r = _resolve(ctx, rid)
        if r is None:
            problems.append(f"không đối chiếu được result_id {rid}")
            continue
        records.append(r)
    cited, unread = citation_ids(args.citations)
    problems += [f"trích dẫn không đọc được: {c}" for c in unread]
    for cid in cited:
        if cid not in seen.provision_ids:
            problems.append(f"trích dẫn {cid} không có trong kết quả công cụ")
    # amounts come from the records' own fields (verify's `records`) and the
    # total; cited provisions get a place in context, not numbers
    context = [
        Passage("", r.document_id, (r.provision_id, *r.source_ids)) for r in records
    ]
    context += [
        Passage("", pid.partition("#")[0], (pid,))
        for pid in cited
        if pid in seen.provision_ids
    ]
    if (total := _total_passage(records)) is not None:
        context.append(total)
    corpus = set(ctx.corpus_ids) | seen.provision_ids
    found = list(verify(args.text, context, corpus, records).problems)
    if args.type == "refusal" or REFUSAL.lower() in args.text.lower():
        found = [p for p in found if p != _NO_CITATION]
    problems += found
    return Check(not problems, tuple(problems))


def row_view(r: Violation) -> dict[str, Any]:
    """One answer-table row, straight from the record (never from the LLM)."""
    return {
        "result_id": violation_id(r),
        "provision_id": r.provision_id,
        "citation": cite(r.provision_id),
        "behavior_text": r.behavior_text,
        "vehicle_type": r.vehicle_type,
        "fine_min": r.fine_min,
        "fine_max": r.fine_max,
        "points": r.points_deducted,
        "suspension_min_months": r.suspension_min_months,
        "suspension_max_months": r.suspension_max_months,
        "valid_from": r.valid_from.isoformat(),
        "valid_to": r.valid_to.isoformat() if r.valid_to else None,
    }
