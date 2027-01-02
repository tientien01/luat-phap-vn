"""The agent tools of SPEC §17.3 (`compare_periods` on MCP only), plain code over loaded corpus data.

Each tool is a Pydantic args model plus a function returning an `Envelope`;
`call` validates raw arguments (an LLM's or an MCP client's) and turns bad
input into an error envelope with a hint, never an exception. Tools hold no
state between calls: a violation's `result_id` names the record itself, so
`compute_total_fine` resolves it from the records alone (the HTTP MCP server
of step 3 stays stateless).
"""

import hashlib
import json
import logging
import re
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Annotated, Any, Literal, NamedTuple

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    model_validator,
)

from luatgt.agent.envelope import Envelope, Provenance, error, not_found
from luatgt.generation import Passage
from luatgt.generation.accident import counted_twice, graver_records
from luatgt.generation.citations import parse_citations
from luatgt.generation.prompts import cite
from luatgt.generation.verify import raw_ids, verify
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.retrieval.temporal import Period, has_date, question_period

log = logging.getLogger(__name__)
POINTS_FROM = date(2025, 1, 1)  # Decree 168/2024 Art. 50: points start here
VehicleType = Literal["car", "motorbike", "tractor", "bicycle", "pedestrian"]
Behavior = Annotated[str, StringConstraints(min_length=1, max_length=500)]
ShortId = Annotated[str, StringConstraints(min_length=1, max_length=200)]
Match = Callable[[str, Sequence[Violation], int], list[tuple[Violation, float]]]
Search = Callable[[str, Period, str | None, int], list[tuple[Chunk, float]]]
History = Callable[[str], list[dict[str, Any]] | None]

_EXCEPTIONS = re.compile(r",?\s*trừ\s+các\s+hành\s+vi", re.IGNORECASE)
_NO_LICENCE = re.compile(r"\s*không có giấy phép lái xe", re.IGNORECASE)
_SEARCH_TEXT = 600  # chars of a chunk shown to the model
MAX_PERIODS = 12  # compare_periods: match calls per request (corpus has <= 10)


@dataclass(frozen=True)
class ToolContext:
    records: Sequence[Violation]
    history: History
    earliest: date
    current: date
    match: Match
    search: Search
    source_urls: Mapping[str, str] = field(default_factory=dict)
    corpus_ids: Collection[str] = frozenset()  # known provision ids


class _Args(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ResolveDateArgs(_Args):
    question: str = Field(min_length=1, max_length=2000)


class SearchProvisionsArgs(_Args):
    query: str = Field(min_length=1, max_length=500)
    as_of: date | None = None
    date_from: date | None = None
    date_to: date | None = None
    vehicle_type: VehicleType | None = None
    limit: int = Field(5, ge=1, le=20)

    @model_validator(mode="after")
    def _one_date_form(self) -> "SearchProvisionsArgs":
        span = (self.date_from, self.date_to)
        if self.as_of is not None and any(d is not None for d in span):
            raise ValueError("give as_of or date_from + date_to, not both")
        if self.as_of is None and None in span:
            raise ValueError("give as_of, or both date_from and date_to")
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from must not be after date_to")
        return self

    def period(self) -> Period:
        if self.as_of is not None:
            return self.as_of, self.as_of
        assert self.date_from is not None and self.date_to is not None
        return self.date_from, self.date_to


class LookupViolationArgs(_Args):
    behaviors: list[Behavior] = Field(min_length=1, max_length=4)
    vehicle_type: VehicleType | None = None
    as_of: date
    limit: int = Field(5, ge=1, le=20)
    response_format: Literal["concise", "detailed"] = "concise"


class ComparePeriodsArgs(_Args):
    behavior: Behavior
    vehicle_type: VehicleType | None = None
    date_from: date | None = None  # default: the corpus start
    date_to: date | None = None  # default: today
    scope: Literal["all", "previous"] = Field(
        "all",
        description='"previous": only today\'s period and the one before it '
        '(for "now versus before"); "all": every period from date_from',
    )
    limit: int = Field(2, ge=1, le=5)

    @model_validator(mode="after")
    def _ordered(self) -> "ComparePeriodsArgs":
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from must not be after date_to")
        return self


class GetProvisionArgs(_Args):
    ref: str = Field(min_length=1, max_length=200)
    as_of: date


class ComputeTotalFineArgs(_Args):
    result_ids: list[ShortId] = Field(min_length=1, max_length=10)
    as_of: date


class FinishArgs(_Args):
    type: Literal["answer", "refusal"]
    text: str = Field(
        max_length=4000,
        description="the answer in Vietnamese, 1-3 sentences. One row: its amounts "
        "with the full citation. Several violations: the total only. Several "
        "periods: how the fine changed, no amounts. With two or more rows no "
        "citation: the rows are shown under the text",
    )
    rows: list[ShortId] = Field(
        default_factory=list,
        max_length=10,
        description="result_id of each violation the answer states, as "
        "lookup_violation returned it (viol:...@...:...)",
    )
    names: list[str] = Field(
        default_factory=list,
        max_length=10,
        description="a short everyday name (2-6 words) for each entry of rows, "
        "same order, in the user's words, no amounts, years or periods "
        '(e.g. "Vượt đèn đỏ")',
    )
    citations: list[ShortId] = Field(
        default_factory=list,
        max_length=20,
        description="provision_id of each provision the answer cites "
        "(e.g. 168/2024/NĐ-CP#D7.K7.c)",
    )


class VerifyAnswerArgs(_Args):
    answer: str = Field(min_length=1, max_length=4000)
    result_ids: list[ShortId] = Field(default_factory=list, max_length=10)
    provision_ids: list[ShortId] = Field(default_factory=list, max_length=20)
    as_of: date


def _valid_at(r: Violation, day: date) -> bool:
    return r.valid_from <= day and (r.valid_to is None or day < r.valid_to)


def violation_id(r: Violation) -> str:
    return f"viol:{r.provision_id}@{r.valid_from.isoformat()}:{r.vehicle_type or 'any'}"


def _resolve(ctx: ToolContext, result_id: str) -> Violation | None:
    head, sep, vehicle = result_id.rpartition(":")
    pid, at, start = head.removeprefix("viol:").rpartition("@")
    if not (sep and at and head.startswith("viol:")):
        return None
    for r in ctx.records:
        if (
            r.provision_id == pid
            and r.valid_from.isoformat() == start
            and (r.vehicle_type or "any") == vehicle
        ):
            return r
    return None


def _provenance(ctx: ToolContext, document_id: str, pid: str, start: date,
                end: date | None) -> Provenance:  # fmt: skip
    return Provenance(
        document_id=document_id, provision_id=pid, citation=cite(pid),
        valid_from=start, valid_to=end, source_url=ctx.source_urls.get(document_id),
    )  # fmt: skip


def _record_provenance(ctx: ToolContext, r: Violation) -> Provenance:
    return _provenance(ctx, r.document_id, r.provision_id, r.valid_from, r.valid_to)


def _concise(text: str) -> str:
    m = _EXCEPTIONS.search(text)
    return (
        text
        if m is None
        else text[: m.start()].rstrip(" ,;") + " (trừ một số hành vi khác)"
    )


def _if_accident(ctx: ToolContext, r: Violation, day: date) -> dict[str, Any]:
    """`if_accident`: the graver violation that replaces `r` when it caused an
    accident; {} when no Clause points to `r`."""
    found = graver_records(r, [g for g in ctx.records if _valid_at(g, day)])
    if not found:
        return {}
    g = found[0]
    return {
        "if_accident": {
            "result_id": violation_id(g),
            "provision_id": g.provision_id,
            "fine_min": g.fine_min,
            "fine_max": g.fine_max,
            "points": g.points_deducted,
            "suspension_min_months": g.suspension_min_months,
            "suspension_max_months": g.suspension_max_months,
        }
    }


def _candidate(r: Violation, score: float, detailed: bool) -> dict[str, Any]:
    return {
        "result_id": violation_id(r),
        "provision_id": r.provision_id,
        "citation": cite(r.provision_id),
        "behavior_text": r.behavior_text if detailed else _concise(r.behavior_text),
        "vehicle_type": r.vehicle_type,
        "applies_to": r.applies_to,
        "fine_min": r.fine_min,
        "fine_max": r.fine_max,
        "points": r.points_deducted,
        "suspension_min_months": r.suspension_min_months,
        "suspension_max_months": r.suspension_max_months,
        "other_penalties": list(r.other_penalties),
        "valid_from": r.valid_from.isoformat(),
        "valid_to": r.valid_to.isoformat() if r.valid_to else None,
        "score": round(score, 4),
    }


def _call_id(name: str, args: BaseModel) -> str:
    digest = hashlib.sha1(args.model_dump_json().encode()).hexdigest()[:10]
    return f"{name}:{digest}"


def resolve_date(ctx: ToolContext, args: ResolveDateArgs) -> Envelope:
    """Read the date or period a question asks about; today when it names none."""
    start, end = question_period(args.question, ctx.current)
    data = {
        "from": start.isoformat(),
        "to": end.isoformat(),
        "source": "question" if has_date(args.question) else "default_today",
        "in_corpus_range": not (end < ctx.earliest or start > ctx.current),
    }
    return Envelope(result_id=_call_id("resolve_date", args), status="ok", data=data)


def whole_corpus(ctx: ToolContext, env: Envelope) -> Envelope:
    """`resolve_date`'s result for a comparison over time: without a date in
    the question it covers the whole corpus (US-03 AC3), with the first day of
    each decree. Amendments inside a decree are left to `missing_periods`: a
    lookup on every amendment day would use up the step budget."""
    if env.status != "ok" or env.data["source"] != "default_today":
        return env
    first: dict[str, date] = {}
    for r in ctx.records:
        first[r.document_id] = min(first.get(r.document_id, r.valid_from), r.valid_from)
    starts = {d for d in first.values() if d <= ctx.current}
    data = {
        "from": ctx.earliest.isoformat(),
        "to": ctx.current.isoformat(),
        "source": "default_corpus_range",
        "in_corpus_range": True,
        "period_starts": [d.isoformat() for d in sorted(starts)],
    }
    hint = (
        "so sánh không nêu ngày: tra lookup_violation một lần ở mỗi ngày trong "
        "period_starts rồi finish, không cần get_provision. Mỗi thời kỳ chỉ lấy đúng "
        "hành vi được hỏi. Thời kỳ không có ứng viên nào đúng hành vi đó thì không đưa "
        "vào rows, không thay bằng hành vi khác, và nói rõ trong text là dữ liệu không "
        "ghi mức phạt cho hành vi này ở thời kỳ đó"
    )
    return env.model_copy(update={"data": data, "hint": hint})


def search_provisions(ctx: ToolContext, args: SearchProvisionsArgs) -> Envelope:
    """Search provision text valid in a date or period, ranked by relevance."""
    hits = ctx.search(args.query, args.period(), args.vehicle_type, args.limit)
    if not hits:
        return not_found(
            "no provision matches in that period; try other words or dates"
        )
    results = [
        {
            "chunk_id": c.id,
            "provision_ids": list(c.provision_ids),
            "citation": cite(c.provision_ids[0]) if c.provision_ids else c.document_id,
            "text": c.text[:_SEARCH_TEXT],
            "valid_from": c.valid_from.isoformat(),
            "valid_to": c.valid_to.isoformat() if c.valid_to else None,
            "score": round(score, 4),
        }
        for c, score in hits
    ]
    prov = [
        _provenance(ctx, c.document_id, pid, c.valid_from, c.valid_to)
        for c, _ in hits
        for pid in c.provision_ids[:1]
    ]
    return Envelope(
        result_id=_call_id("search_provisions", args), status="ok",
        data={"results": results}, provenance=prov,
    )  # fmt: skip


def lookup_violation(ctx: ToolContext, args: LookupViolationArgs) -> Envelope:
    """Find the violation records (fine, points, suspension) for 1-4 behaviors
    at a date; one candidate list per behavior, best match first."""
    pool = [
        r
        for r in ctx.records
        if _valid_at(r, args.as_of)
        and (args.vehicle_type is None or r.vehicle_type in (args.vehicle_type, None))
    ]
    detailed = args.response_format == "detailed"
    results, prov, seen = [], [], set()
    for behavior in args.behaviors:
        ranked = ctx.match(behavior, pool, args.limit) if pool else []
        results.append(
            {
                "behavior": behavior,
                "status": "ok" if ranked else "not_found",
                "candidates": [
                    _candidate(r, s, detailed) | _if_accident(ctx, r, args.as_of)
                    for r, s in ranked
                ],
            }
        )
        for r, _ in ranked:
            if (key := violation_id(r)) not in seen:
                seen.add(key)
                prov.append(_record_provenance(ctx, r))
    if not any(item["candidates"] for item in results):
        return not_found(
            "no violation record is valid at that date for that vehicle",
            {"results": results},
        )
    return Envelope(
        result_id=_call_id("lookup_violation", args), status="ok",
        data={"results": results}, provenance=prov,
    )  # fmt: skip


def _period_text(ctx: ToolContext, r: Violation) -> str:
    """The record's own validity in words, written by code (never the LLM)."""
    start = f"từ {r.valid_from:%d/%m/%Y}"
    if r.valid_to is None or r.valid_to > ctx.current:
        return f"{start} đến nay"
    return f"{start} đến {r.valid_to - timedelta(days=1):%d/%m/%Y}"


def _first(period: Mapping[str, Any]) -> str | None:
    cands = period["candidates"]
    return cands[0]["result_id"] if cands else None


def _previous(periods: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Today's period and the latest earlier `ok` one whose first candidate
    differs: "now versus before" picked by code, not by the model."""
    if not periods:
        return periods
    last = periods[-1]
    earlier = next(
        (
            p
            for p in reversed(periods[:-1])
            if p["status"] == "ok" and _first(p) != _first(last)
        ),
        None,
    )
    return [last] if earlier is None else [earlier, last]


def compare_periods(ctx: ToolContext, args: ComparePeriodsArgs) -> Envelope:
    """The fine records for one behavior in every period between the dates
    (default: all the data), oldest first: one candidate list per period,
    adjacent periods with the same candidates merged. Use it to compare fines
    over time instead of one lookup_violation per period."""
    lo = max(args.date_from or ctx.earliest, ctx.earliest)
    hi = min(args.date_to or ctx.current, ctx.current)
    if lo > hi:
        return not_found(
            f"the data covers {ctx.earliest.isoformat()} to "
            f"{ctx.current.isoformat()}; pick dates inside that range"
        )
    fitting = [
        r
        for r in ctx.records
        if args.vehicle_type is None or r.vehicle_type in (args.vehicle_type, None)
    ]
    edges = {lo} | {
        d
        for r in fitting
        for d in (r.valid_from, r.valid_to)
        if d is not None and lo < d <= hi
    }
    starts = sorted(edges)
    truncated = len(starts) > MAX_PERIODS  # keep the latest periods
    starts = starts[-MAX_PERIODS:]
    periods: list[dict[str, Any]] = []
    prov: list[Provenance] = []
    seen: set[str] = set()
    by_id: dict[str, Violation] = {}
    last_pool: list[Violation] | None = None
    ranked: list[tuple[Violation, float]] = []
    for i, start in enumerate(starts):
        end = starts[i + 1] - timedelta(days=1) if i + 1 < len(starts) else hi
        pool = [r for r in fitting if _valid_at(r, start)]
        if pool != last_pool:  # an unchanged pool ranks the same: no new match
            ranked = ctx.match(args.behavior, pool, args.limit) if pool else []
            last_pool = pool
        candidates = [
            {**_candidate(r, s, False), "period_text": _period_text(ctx, r)}
            for r, s in ranked
        ]
        ids = [c["result_id"] for c in candidates]
        last = periods[-1] if periods else None
        if last is not None and [c["result_id"] for c in last["candidates"]] == ids:
            last["to"] = end.isoformat()
        else:
            periods.append({
                "from": start.isoformat(), "to": end.isoformat(),
                "status": "ok" if candidates else "not_found",
                "candidates": candidates,
            })  # fmt: skip
        for r, _ in ranked:
            by_id.setdefault(violation_id(r), r)
    if args.scope == "previous":
        periods = _previous(periods)
    for p in periods:
        for c in p["candidates"]:
            if (key := c["result_id"]) not in seen:
                seen.add(key)
                prov.append(_record_provenance(ctx, by_id[key]))
    data: dict[str, Any] = {"behavior": args.behavior, "results": periods}
    if truncated:
        data["truncated"] = True
    if not prov:
        return not_found("no violation record matches in that period", data)
    return Envelope(
        result_id=_call_id("compare_periods", args), status="ok",
        data=data, provenance=prov,
    )  # fmt: skip


class _Version(NamedTuple):
    valid_from: date
    valid_to: date | None
    amended_by: Any
    content: str | None


def _day(value: Any) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value))


def _timeline(versions: Sequence[Mapping[str, Any]]) -> list[_Version]:
    return [
        _Version(
            _day(v["valid_from"]), _day(v["valid_to"]) if v["valid_to"] else None,
            v.get("amended_by"), v.get("content"),
        )
        for v in versions
    ]  # fmt: skip


def _version_at(timeline: Sequence[_Version], day: date) -> _Version | None:
    return next(
        (
            v
            for v in timeline
            if v.valid_from <= day and (v.valid_to is None or day < v.valid_to)
        ),
        None,
    )


def get_provision(ctx: ToolContext, args: GetProvisionArgs) -> Envelope:
    """The text of one provision valid at a date, plus every version's interval."""
    if "#" in args.ref:
        pid = args.ref.strip()
    else:
        ids = parse_citations(args.ref)
        if not ids:
            return error(
                "ref must be a provision id like 168/2024/NĐ-CP#D7.K7.c or a "
                "citation with a document number, e.g. điểm c khoản 7 Điều 7 "
                "Nghị định 168/2024/NĐ-CP"
            )
        pid = ids[0]
    versions = ctx.history(pid)
    if versions is None:
        return not_found(f"unknown provision {pid}")
    timeline = _timeline(versions)
    current = _version_at(timeline, args.as_of)
    data = {
        "provision_id": pid,
        "citation": cite(pid),
        "as_of": args.as_of.isoformat(),
        "text": current.content if current else None,
        "timeline": [
            {
                "valid_from": v.valid_from.isoformat(),
                "valid_to": v.valid_to.isoformat() if v.valid_to else None,
                "amended_by": v.amended_by,
            }
            for v in timeline
        ],
    }
    if current is None:
        return not_found(f"{pid} has no version valid at {args.as_of}", data)
    document_id = pid.partition("#")[0]
    prov = [_provenance(ctx, document_id, pid, current.valid_from, current.valid_to)]
    return Envelope(
        result_id=_call_id("get_provision", args), status="ok", data=data,
        provenance=prov,
    )  # fmt: skip


def _total_points(records: Sequence[Violation], as_of: date) -> int | None:
    if as_of < POINTS_FROM:
        return None
    if any((r.suspension_max_months or 0) > 0 for r in records):
        return 0
    if any(_NO_LICENCE.match(r.behavior_text) for r in records):
        return 0  # no valid licence, so none to deduct from
    return max(r.points_deducted or 0 for r in records)


def _vnd(value: int) -> str:
    return f"{value:,}".replace(",", ".")


def compute_total_fine(ctx: ToolContext, args: ComputeTotalFineArgs) -> Envelope:
    """Total penalty for several violations punished together (SPEC §17.3):
    fines add up; points of the highest-point violation only, none when one
    suspends the licence, no points before 2025-01-01."""
    if len(set(args.result_ids)) != len(args.result_ids):
        return error("each result_id may appear once; a violation is fined once")
    rows = [(rid, _resolve(ctx, rid)) for rid in args.result_ids]
    missing = [rid for rid, r in rows if r is None]
    if missing:
        return not_found(
            "unknown result_id: " + ", ".join(missing)
            + "; use ids returned by lookup_violation"
        )  # fmt: skip
    records = [r for _, r in rows if r is not None]
    stale = [violation_id(r) for r in records if not _valid_at(r, args.as_of)]
    if stale:
        return error(f"not valid at {args.as_of}: " + ", ".join(stale))
    if twice := counted_twice(records):
        return error(
            "; ".join(
                f"{violation_id(g)} replaces {violation_id(b)} when it caused an "
                "accident: never add the two"
                for b, g in twice
            )
        )
    suspends = [r for r in records if (r.suspension_max_months or 0) > 0]
    points = _total_points(records, args.as_of)
    others = list(dict.fromkeys(p for r in records for p in r.other_penalties))
    data = {
        "fine_min": sum(r.fine_min or 0 for r in records),
        "fine_max": sum(r.fine_max or 0 for r in records),
        "points": points,
        "rows": [_candidate(r, 1.0, detailed=False) for r in records],
        "suspensions": [
            {
                "result_id": violation_id(r),
                "min_months": r.suspension_min_months,
                "max_months": r.suspension_max_months,
            }
            for r in suspends
        ],
        "other_penalties": others,
        # warning-only rows ("Phạt cảnh cáo") add no fine: named, not hidden
        "no_fine": [violation_id(r) for r in records if r.fine_min is None],
    }
    return Envelope(
        result_id=_call_id("compute_total_fine", args), status="ok", data=data,
        provenance=[_record_provenance(ctx, r) for r in records],
    )  # fmt: skip


def finish(ctx: ToolContext, args: FinishArgs) -> Envelope:
    """End with the answer (or a refusal), its per-violation rows and citations;
    every amount in the text must come from an earlier tool result."""
    return Envelope(
        result_id=_call_id("finish", args), status="ok", data=args.model_dump()
    )


HISTORY_CHECKS = 30  # citations looked up in history per verify_answer call


class _KnownIds(Collection[str]):
    """Provision ids that exist: the context's set, else any with a history,
    looked up at most `HISTORY_CHECKS` times (each is a DB query when served);
    ids past that are `skipped` and count as unknown."""

    def __init__(self, ctx: ToolContext) -> None:
        self.ctx = ctx
        self.seen: dict[str, bool] = {}
        self.skipped: list[str] = []

    def __contains__(self, pid: object) -> bool:
        if not isinstance(pid, str):
            return False
        if pid in self.ctx.corpus_ids:
            return True
        if pid not in self.seen:
            if len(self.seen) >= HISTORY_CHECKS:
                self.skipped.append(pid)
                return False
            self.seen[pid] = self.ctx.history(pid) is not None
        return self.seen[pid]

    def __iter__(self) -> Iterator[str]:
        return iter(self.ctx.corpus_ids)

    def __len__(self) -> int:
        return len(self.ctx.corpus_ids)


def verify_answer(ctx: ToolContext, args: VerifyAnswerArgs) -> Envelope:
    """Check an answer before giving it: every citation must exist and be among
    the given ids, every amount must appear in the cited records or provision
    texts, or be the total compute_total_fine gives for the given result_ids. Pass the result_ids and provision_ids the answer relied on, and
    as_of; ids are resolved again here, so nothing is remembered between
    calls."""
    context: list[Passage] = []
    records: list[Violation] = []
    prov: list[Provenance] = []
    unresolved: list[str] = []

    def text_at(pid: str) -> _Version | None:
        versions = ctx.history(pid)
        return _version_at(_timeline(versions), args.as_of) if versions else None

    for rid in dict.fromkeys(args.result_ids):
        r = _resolve(ctx, rid)
        if r is None or not _valid_at(r, args.as_of):
            unresolved.append(rid)
            continue
        records.append(r)
        prov.append(_record_provenance(ctx, r))
        version = text_at(r.provision_id)
        text = version.content if version and version.content else ""
        # its source provisions back its months and points in `verify`
        ids = (r.provision_id, *r.source_ids)
        context.append(Passage(text, r.document_id, ids))
    for pid in dict.fromkeys(args.provision_ids):
        version = text_at(pid)
        if version is None:
            unresolved.append(pid)
            continue
        document_id = pid.partition("#")[0]
        context.append(Passage(version.content or "", document_id, (pid,)))
        prov.append(
            _provenance(ctx, document_id, pid, version.valid_from, version.valid_to)
        )
    if len(records) > 1:  # the total compute_total_fine gives for these ids
        fine_min = sum(r.fine_min or 0 for r in records)
        fine_max = sum(r.fine_max or 0 for r in records)
        total = f"Tổng: {_vnd(fine_min)} đồng đến {_vnd(fine_max)} đồng"
        if (points := _total_points(records, args.as_of)) is not None:
            total += f", trừ {points} điểm"
        ids = tuple(dict.fromkeys(r.provision_id for r in records))
        context.append(Passage(total + ".", ids[0].partition("#")[0], ids))
    known = _KnownIds(ctx)
    check = verify(args.answer, context, known, records)
    problems = [f"không đối chiếu được id {i} tại {args.as_of}" for i in unresolved]
    problems += check.problems
    if known.skipped:
        problems.append(
            f"{len(set(known.skipped))} trích dẫn không được kiểm tra "
            f"(quá {HISTORY_CHECKS} trích dẫn ngoài danh mục)"
        )
    citations = list(dict.fromkeys(parse_citations(args.answer) + raw_ids(args.answer)))
    data = {
        "ok": not problems,
        "problems": problems,
        "citations": citations,
        "unresolved": unresolved,
    }
    return Envelope(
        result_id=_call_id("verify_answer", args), status="ok", data=data,
        provenance=prov,
    )  # fmt: skip


Tool = tuple[type[_Args], Callable[[ToolContext, Any], Envelope]]

TOOLS: dict[str, Tool] = {
    "resolve_date": (ResolveDateArgs, resolve_date),
    "search_provisions": (SearchProvisionsArgs, search_provisions),
    "lookup_violation": (LookupViolationArgs, lookup_violation),
    "get_provision": (GetProvisionArgs, get_provision),
    "compute_total_fine": (ComputeTotalFineArgs, compute_total_fine),
    "finish": (FinishArgs, finish),
}

# what the MCP server exposes (SPEC §17.5): no `finish`, plus `verify_answer`
PUBLIC_TOOLS: dict[str, Tool] = {
    **{name: tool for name, tool in TOOLS.items() if name != "finish"},
    # MCP only (Q10 A): on dev C the mini agent answered worse with it
    "compare_periods": (ComparePeriodsArgs, compare_periods),
    "verify_answer": (VerifyAnswerArgs, verify_answer),
}


def _hint(exc: ValidationError) -> str:
    parts = []
    for e in exc.errors()[:3]:
        loc = ".".join(str(p) for p in e["loc"]) or "arguments"
        parts.append(f"{loc}: {e['msg']}")
    return "; ".join(parts)


INTERNAL_ERROR = "internal error; retry later or answer without this tool"


def call(
    ctx: ToolContext, name: str, args: object, tools: Mapping[str, Tool] = TOOLS
) -> Envelope:
    """Run tool `name` on raw arguments; bad input → an error envelope."""
    if name not in tools:
        return error(f"unknown tool {name!r}; tools: {', '.join(tools)}")
    model, fn = tools[name]
    if isinstance(args, str):
        try:
            raw = json.loads(args)
        except (json.JSONDecodeError, RecursionError) as exc:
            msg = exc.msg if isinstance(exc, json.JSONDecodeError) else "too deep"
            return error(f"arguments are not valid JSON: {msg}")
    else:
        raw = args
    if not isinstance(raw, Mapping):
        return error("arguments must be a JSON object")
    try:
        parsed = model.model_validate(dict(raw))
    except ValidationError as exc:
        return error(_hint(exc))
    try:
        return fn(ctx, parsed)
    except Exception:  # a backend failure (DB, models) must not reach a client
        log.exception("tool %s failed", name)
        return error(INTERNAL_ERROR)


def openai_tools() -> list[dict[str, Any]]:
    """The tools in the OpenAI function-calling schema."""
    return [
        {
            "type": "function",
            "function": {
                "name": name,
                "description": " ".join((fn.__doc__ or name).split()),
                "parameters": model.model_json_schema(),
            },
        }
        for name, (model, fn) in TOOLS.items()
    ]


# kept for strict mode; bounds the model cannot be held to are still checked
# by `call()` (Pydantic), so dropping them here loosens nothing
_STRICT_KEYS = {
    "type", "properties", "required", "additionalProperties", "items", "enum",
    "anyOf", "$defs", "$ref", "description", "const", "format", "pattern",
    "minimum", "maximum", "minItems", "maxItems",
}  # fmt: skip


def _nullable(schema: dict[str, Any]) -> dict[str, Any]:
    if "$ref" in schema:
        return {"anyOf": [schema, {"type": "null"}]}
    if "anyOf" in schema:
        options = schema["anyOf"]
        if not any(o.get("type") == "null" for o in options):
            options = [*options, {"type": "null"}]
        return {**schema, "anyOf": options}
    out = dict(schema)
    kind = out.get("type")
    if isinstance(kind, str):
        out["type"] = [kind, "null"]
    elif isinstance(kind, list) and "null" not in kind:
        out["type"] = [*kind, "null"]
    if "enum" in out and None not in out["enum"]:
        out["enum"] = [*out["enum"], None]
    return out


def _strict(schema: Any) -> Any:
    """OpenAI strict mode: every object closed, every property required, an
    optional property as a `null` union (the loop reads null as the default)."""
    if isinstance(schema, list):
        return [_strict(s) for s in schema]
    if not isinstance(schema, dict):
        return schema
    out = {k: _strict(v) for k, v in schema.items() if k in _STRICT_KEYS}
    if "$defs" in out:
        out["$defs"] = {k: _strict(v) for k, v in schema["$defs"].items()}
    if "properties" in out:
        props = {k: _strict(v) for k, v in schema["properties"].items()}
        required = set(schema.get("required", []))
        out["properties"] = {
            k: v if k in required else _nullable(v) for k, v in props.items()
        }
        out["required"] = list(props)
        out["additionalProperties"] = False
    elif out.get("type") == "object":
        out["additionalProperties"] = False
    return out


def agent_tools(strict: bool = True) -> list[dict[str, Any]]:
    """The six agent tools for the loop; `strict` asks the server to keep
    arguments to the schema (servers without strict mode get the plain one)."""
    tools = openai_tools()
    if not strict:
        return tools
    return [
        {
            "type": "function",
            "function": {
                **t["function"],
                "parameters": _strict(t["function"]["parameters"]),
                "strict": True,
            },
        }
        for t in tools
    ]
