"""The check every `finish` passes before the agent answers (SPEC §17.3).

A number in the answer must come from a violation record the run looked up
(`rows`) or from the total of those rows; a citation must be a provision some
tool of this run returned. The check reads the run's evidence, never the
message history, so trimming what the model sees cannot weaken it. Records
are resolved at their own dates, so a comparison across periods checks too.
"""

import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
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
from luatgt.generation.accident import counted_twice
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


# "3.000.000 (đồng) đến 6.000.000 đồng", "3 - 6 triệu đồng": one range of fines
_MONEY = r"(?:nghìn|ngàn|triệu)(?:\s+đồng)?|đồng|vnđ|vnd|đ"
_RANGE = re.compile(
    rf"(?<![\d.,/])\d[\d.,]*\s*(?:(?:{_MONEY})\s*)?(?:đến|tới|[-–])\s*"
    rf"\d[\d.,]*\s*(?:{_MONEY})(?!\w)",
    re.IGNORECASE,
)
# "mức phạt (lỗi này) đã tăng từ ...", "cao hơn mức áp dụng trước năm 2025": a
# claim on two periods. "mức áp dụng trước ngày ..." alone only names a period
_IN = r"(?:[^.\n]|\.(?=\d))*?"  # the same sentence, over the dots of an amount
_NOT = r"(?<!không )(?<!không hề )(?<!chưa )"
_UP = re.compile(
    rf"mức phạt{_IN}\b{_NOT}(?:đã tăng|tăng (?:từ|lên|so|dần|mạnh))\b(?! (?:nếu|khi)\b)"
    rf"|\b{_NOT}cao hơn (?:so với )?(?:mức )?(?:phạt )?(?:áp dụng )?trước\b",
    re.IGNORECASE,
)
_DOWN = re.compile(
    rf"mức phạt{_IN}\b{_NOT}(?:đã giảm|giảm (?:từ|xuống|so|dần|mạnh))\b(?! (?:nếu|khi)\b)"
    rf"|\b{_NOT}thấp hơn (?:so với )?(?:mức )?(?:phạt )?(?:áp dụng )?trước\b",
    re.IGNORECASE,
)
_SO_VOI = re.compile(r"\bso với trước\b", re.IGNORECASE)
_SAME = re.compile(
    r"\bkhông (?:hề )?(?:thay đổi|đổi|tăng|giảm)\b|\bgiữ nguyên\b", re.IGNORECASE
)
# the day a change starts; "từ ngày ... đến nay" names the span compared instead
_SINCE = re.compile(
    r"\btừ (?:ngày )?(\d{1,2})/(\d{1,2})/(\d{4})\b(?!\s+(?:đến|tới))", re.IGNORECASE
)
_NAME_MAX = 60
_YEAR = re.compile(r"(?<!\d)(?:19|20)\d\d(?!\d)")


RECORD_TOOLS = ("lookup_violation", "compare_periods")  # tools that give result_ids


@dataclass
class Evidence:
    """What the tools of one run returned."""

    result_ids: set[str] = field(default_factory=set)  # from RECORD_TOOLS
    provision_ids: set[str] = field(default_factory=set)  # from any tool
    scores: dict[str, float] = field(default_factory=dict)  # best match per record
    texts: list[str] = field(default_factory=list)  # provision text read

    def add(self, name: str, env: Envelope) -> None:
        self.provision_ids |= {p.provision_id for p in env.provenance}
        data: Any = env.data
        if not isinstance(data, dict):
            return
        for item in data.get("results") or []:
            if not isinstance(item, dict):
                continue
            self.provision_ids |= set(item.get("provision_ids") or [])
            self.texts += [item["text"]] if item.get("text") else []
            for cand in item.get("candidates") or []:
                if not isinstance(cand, dict):
                    continue
                if name in RECORD_TOOLS and cand.get("result_id"):
                    rid = cand["result_id"]
                    self.result_ids.add(rid)
                    best = max(self.scores.get(rid, 0.0), cand.get("score") or 0.0)
                    self.scores[rid] = best
                if cand.get("provision_id"):
                    self.provision_ids.add(cand["provision_id"])
                if graver := cand.get("if_accident"):
                    self.provision_ids.add(graver["provision_id"])
                    if name in RECORD_TOOLS:
                        self.result_ids.add(graver["result_id"])
        if name == "get_provision" and data.get("provision_id"):
            self.provision_ids.add(data["provision_id"])
            self.texts.append(str(data))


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
    offender's violations: different periods, different vehicle types (rows
    listed per vehicle are alternatives, not fines added together), or an act
    beside the graver one that replaces it after an accident."""
    if counted_twice(records):
        return None
    vehicles = {r.vehicle_type for r in records if r.vehicle_type is not None}
    return shared_day(records) if len(vehicles) <= 1 else None


def by_vehicle(records: Sequence[Violation]) -> list[list[Violation]]:
    """The rows a total may cover: all of them for one vehicle type, else one
    group per type (rows of no type count in each): "xe máy tổng ..., ô tô tổng
    ..." are alternatives, each with its own total."""
    named = dict.fromkeys(r.vehicle_type for r in records if r.vehicle_type)
    if len(named) <= 1:
        return [list(records)]
    return [[r for r in records if r.vehicle_type in (v, None)] for v in named]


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


def _row_line(r: Violation, name: str | None) -> str:
    title = name or r.behavior_text.strip().rstrip(".;")
    if r.vehicle_type in VEHICLES:
        title += f" ({VEHICLES[r.vehicle_type]})"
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
    return f"- {title}: {fine}; áp dụng từ {r.valid_from:%d/%m/%Y} {until}, theo {cite(r.provision_id)}."


def with_row_lines(
    text: str, records: Sequence[Violation], names: Mapping[str, str]
) -> str:
    """The full answer (§9): the prose plus one line per row whose fine or
    citation the prose leaves out; rows of different periods are always listed,
    since the prose may leave their dates out. The UI shows the rows as a table
    or list instead; the evaluation and other API clients read them here."""
    if len(records) < 2:
        return text
    stated = parse_amounts(text).vnd
    cited = parse_citations(text)
    periods = shared_day(records) is None
    if periods:  # oldest first (US-03 AC1)
        records = sorted(records, key=lambda r: r.valid_from)
    lines = [
        _row_line(r, names.get(violation_id(r)))
        for r in records
        if periods
        or r.provision_id not in cited
        or not {r.fine_min, r.fine_max} - {None} <= stated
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


def _range_problems(text: str, records: Sequence[Violation]) -> list[str]:
    """Fine ranges that are no row's and not the total's: each number may be
    backed while the pair joins two rows ("3.000.000 đến 6.000.000" out of
    3-5 and 4-6 million)."""
    ranges = {(r.fine_min, r.fine_max) for r in records}
    ranges |= {(r.org_fine_min, r.org_fine_max) for r in records}
    for rows in by_vehicle(records):
        if len(rows) > 1 and total_day(rows) is not None:
            low = sum(r.fine_min or 0 for r in rows)
            ranges.add((low, sum(r.fine_max or 0 for r in rows)))
    found = [
        tuple(v for kind, v in parse_amounts(m[0]).ordered if kind == "vnd")
        for m in _RANGE.finditer(unicodedata.normalize("NFC", text))
    ]
    return [
        f"khoảng tiền từ {_vnd(pair[0])} đến {_vnd(pair[1])} đồng không phải mức "
        "phạt của một vi phạm trong rows hay tổng của rows; không gộp các mức khác nhau"
        for pair in dict.fromkeys(found)
        if len(pair) == 2 and pair not in ranges
    ]


# On the 27 dev comparisons every right row scored 0.94 or more and the one
# wrong row 0.46. On bge's score scale: another agent reranker needs its own.
UNLIKE_BELOW = 0.5


def unlike_rows(args: FinishArgs, seen: Evidence) -> list[str]:
    """Rows of a comparison that match no behavior looked up: with "one row per
    period" to fill, the model put a railway offence where the decree had no
    rule for the act asked about."""
    return [
        f"{rid} không phải hành vi được hỏi: bỏ khỏi rows, và nói rõ trong text là "
        "dữ liệu không ghi mức phạt cho hành vi này ở thời kỳ đó"
        for rid in dict.fromkeys(args.rows)
        if seen.scores.get(rid, 1.0) < UNLIKE_BELOW
    ]


_TIMES = re.compile(r"\b(?:một|hai|ba|bốn|năm|\d+) lần\b", re.IGNORECASE)


def counted_changes(text: str) -> list[str]:
    """The prompt forbids counting changes, and nothing can check a count: with
    2020 and 2022 both higher, the model wrote "tăng một lần"."""
    found = _TIMES.search(unicodedata.normalize("NFC", text))
    return [f'bỏ "{found[0]}": không tự đếm số lần tăng, giảm'] if found else []


def _words(text: str) -> list[str]:
    return re.findall(r"\w+", unicodedata.normalize("NFC", text).lower())


def with_versions(
    ctx: ToolContext, args: FinishArgs, first: date, last: date
) -> FinishArgs:
    """Accepted `args` with the other versions of each row's provision that were
    valid in first..last: an amendment often changes only the fine, and one
    lookup shows one version. Only when the act is worded the same; a reworded
    point may name another act, so that is left to the model
    (`missing_periods`). Call it after `check_finish`: a number the model never
    saw must not be backed by a row it never saw. The limit on `rows` is for the
    model's own."""
    records = finish_records(ctx, args)
    names = args.names if len(args.names) == len(args.rows) else []
    rows, more = list(args.rows), list(names)
    for r in records:
        for v in ctx.records:
            if (
                (v.provision_id, v.vehicle_type) == (r.provision_id, r.vehicle_type)
                and v.valid_from <= last
                and (v.valid_to is None or v.valid_to > first)
                and (rid := violation_id(v)) not in rows
                and _words(v.behavior_text) == _words(r.behavior_text)
            ):
                rows.append(rid)
                if names:
                    more.append(names[args.rows.index(violation_id(r))])
    return args.model_copy(update={"rows": rows, "names": more or args.names})


def version_problems(text: str, records: Sequence[Violation]) -> list[str]:
    """What the prose, written before `with_versions` added rows, gets wrong
    about them: a change they do not show, or "no change" when they differ."""
    problems = _change_problems(text, records)
    text = unicodedata.normalize("NFC", text)
    if _SAME.search(text) and not (_UP.search(text) or _DOWN.search(text)):
        fines: dict[str | None, set[tuple[int | None, int | None]]] = {}
        for r in records:
            fines.setdefault(r.vehicle_type, set()).add((r.fine_min, r.fine_max))
        if any(len(f) > 1 for f in fines.values()):
            problems.append("text nói mức phạt không đổi nhưng rows có mức khác nhau")
    return problems


def missing_periods(
    records: Sequence[Violation], first: date, last: date
) -> list[tuple[date, date]]:
    """The parts of first..last (inclusive) that no record covers, per vehicle
    type (US-03 AC1, "no gaps"); a record for any vehicle covers them all."""
    day = timedelta(days=1)
    gaps: dict[tuple[date, date], None] = {}
    named = dict.fromkeys(r.vehicle_type for r in records if r.vehicle_type)
    for vehicle in named or [None]:
        at = first
        own = [r for r in records if r.vehicle_type in (vehicle, None)]
        for r in sorted(own, key=lambda r: r.valid_from):
            if at < r.valid_from and at <= last:
                gaps[at, min(r.valid_from - day, last)] = None
            at = max(at, r.valid_to or last + day)
        if at <= last:
            gaps[at, last] = None
    return list(gaps)


def with_uncovered(
    text: str, records: Sequence[Violation], first: date, last: date, today: date
) -> str:
    """A comparison that still leaves a period out says so (§17.3): the model
    may have had no step left to look it up. It says the answer does not cover
    the period, not that no fine existed. Without rows nothing shows what is
    left out (a comparison of rules, not fines)."""
    if not records:
        return text
    vehicles: list[str | None] = [
        *dict.fromkeys(r.vehicle_type for r in records if r.vehicle_type)
    ]
    owners: dict[tuple[date, date], list[str | None]] = {}
    for v in vehicles or [None]:
        own = [r for r in records if r.vehicle_type in (v, None)]
        for gap in missing_periods(own, first, last):
            owners.setdefault(gap, []).append(v)
    if not owners:
        return text
    spans = []
    for (a, b), who in sorted(owners.items(), key=lambda item: item[0]):
        span = f"từ {a:%d/%m/%Y} đến " + ("nay" if b == today else f"{b:%d/%m/%Y}")
        if len(who) < len(vehicles):
            span += f" ({' và '.join(VEHICLES.get(v or '', v or '') for v in who)})"
        spans.append(span)
    return (
        f"{text.rstrip()}\n\nCâu trả lời này chưa bao gồm giai đoạn {'; '.join(spans)}."
    )


def _change_problems(text: str, records: Sequence[Violation]) -> list[str]:
    """A claim that the fine rose or fell needs rows of two periods that show
    it: the direction, and on the day it names the fine must have changed so."""
    text = unicodedata.normalize("NFC", text)
    up, down = _UP.search(text), _DOWN.search(text)
    if not (up or down or (_SO_VOI.search(text) and not _SAME.search(text))):
        return []
    if not records or shared_day(records) is not None:
        return [
            (
                "text so sánh mức phạt giữa các thời kỳ nhưng rows chỉ có một thời kỳ; "
                "đưa result_id của từng thời kỳ vào rows"
            )
        ]
    rose, fell = set(), set()  # the days a fine rose or fell against the one before
    for b in records:
        before = [
            a
            for a in records
            if a.vehicle_type == b.vehicle_type
            and a.valid_to is not None
            and a.valid_to <= b.valid_from
        ]
        if not before:
            continue
        a = max(before, key=lambda r: r.valid_from)
        diffs = (
            (b.fine_min or 0) - (a.fine_min or 0),
            (b.fine_max or 0) - (a.fine_max or 0),
        )
        if max(diffs) > 0:
            rose.add(b.valid_from)
        if min(diffs) < 0:
            fell.add(b.valid_from)
    problems = []
    if up and not rose:
        problems.append("text nói mức phạt tăng nhưng rows không cho thấy điều đó")
    if down and not fell:
        problems.append("text nói mức phạt giảm nhưng rows không cho thấy điều đó")
    for s in _SENTENCE_END.split(text):
        days = (rose if _UP.search(s) else set()) | (fell if _DOWN.search(s) else set())
        if not (_UP.search(s) or _DOWN.search(s)):
            continue
        starts = {(day.day, day.month, day.year) for day in days}
        problems += [
            f"mức phạt trong rows không thay đổi như vậy từ ngày {d}/{m}/{y}"
            for d, m, y in _SINCE.findall(s)
            if (int(d), int(m), int(y)) not in starts
        ]
    return problems


def row_names(args: FinishArgs) -> dict[str, str]:
    """result_id → the short name `finish` gave it. A name is a label only, so
    a blank or long one, or one with an amount or a year (dates come from the
    record), is dropped, not rejected. Fewer or more names than rows: nobody
    knows which row lacks one, so all are dropped."""
    out: dict[str, str] = {}
    if len(args.names) != len(args.rows):
        return out
    for rid, name in zip(args.rows, args.names, strict=False):
        name = " ".join(name.split())
        if not name or len(name) > _NAME_MAX:
            continue
        if not parse_amounts(name).ordered and not _YEAR.search(name):
            out.setdefault(rid, name)
    return out


def finish_records(ctx: ToolContext, args: FinishArgs) -> list[Violation]:
    return [r for rid in dict.fromkeys(args.rows) if (r := _resolve(ctx, rid))]


def check_finish(
    ctx: ToolContext, args: FinishArgs, seen: Evidence, question: str = ""
) -> Check:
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
    totals = [_total_passage(rows) for rows in by_vehicle(records)]
    context += [t for t in totals if t is not None]
    corpus = set(ctx.corpus_ids) | seen.provision_ids
    text = args.text
    if len(records) > 1:
        # every row is shown with its own citation, so the prose may leave some
        # out: a sentence that cites nothing is checked against all the rows
        named = parse_citations(text)
        left_out = [
            cite(r.provision_id) for r in records if r.provision_id not in named
        ]
        text = "\n\n".join([text, *left_out])
    found = list(verify(text, context, corpus, records, question, seen.texts).problems)
    if len(records) > 1:
        found += _range_problems(args.text, records)
    found += _change_problems(args.text, records)
    if args.type == "refusal" or REFUSAL.lower() in args.text.lower():
        found = [p for p in found if p != _NO_CITATION]
    problems += found
    return Check(not problems, tuple(problems))


def row_view(r: Violation, name: str | None = None) -> dict[str, Any]:
    """One answer-table row, straight from the record; only `name`, a short
    label, is the model's."""
    return {
        "result_id": violation_id(r),
        "provision_id": r.provision_id,
        "citation": cite(r.provision_id),
        "name": name,
        "behavior_text": r.behavior_text,
        "vehicle_type": r.vehicle_type,
        "fine_min": r.fine_min,
        "fine_max": r.fine_max,
        "points": r.points_deducted,
        "suspension_min_months": r.suspension_min_months,
        "suspension_max_months": r.suspension_max_months,
        "other_penalties": list(r.other_penalties),  # verbatim sentences
        "valid_from": r.valid_from.isoformat(),
        "valid_to": r.valid_to.isoformat() if r.valid_to else None,
    }
