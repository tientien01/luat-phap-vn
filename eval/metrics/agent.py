"""Agent eval metrics (SPEC §11.6; plan m9a step 6, Interface): total fine
accuracy, evidence recall, stage times, pass@k / pass^k, failure classes and
the §11.4 configuration choice. Pure functions: no LLM, no network."""

import re
import unicodedata
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from math import comb
from typing import Any

from eval.gold_total import GoldRow, GoldTotal
from eval.schema import Sample
from luatgt.generation.numbers import parse_amounts

TOTAL_KEYS = ("fine_min", "fine_max", "points")
STAGES = ("llm", "tool", "check", "fallback")
FAILURE_CLASSES = (
    "gold_not_in_candidates",
    "not_picked",
    "wrong_record_data",
    "wrong_total",
    "finish_rejected",
    "fallback",
)


def _same(got: Any, gold: Any) -> bool:
    """Equal as an integral number (25 == 25.0), or both None; a bool or a
    string never matches a number."""
    if gold is None or got is None:
        return got is None and gold is None
    if isinstance(got, bool) or not isinstance(got, int | float):
        return False
    return float(got).is_integer() and int(got) == gold


def total_correct(got: Mapping[str, Any] | None, gold: GoldTotal) -> float:
    if got is None or any(k not in got for k in TOTAL_KEYS):
        return 0.0
    return float(all(_same(got[k], getattr(gold, k)) for k in TOTAL_KEYS))


RECORDS_FROM = date(2016, 8, 1)  # Decree 46/2016: the first violation records


def period_gaps(
    rows: Sequence[Mapping[str, Any]], period: tuple[date, date] | None
) -> list[str] | None:
    """The parts of `period` that no row covers ("no gaps", US-03 AC1), per
    vehicle type, as "from..to" (inclusive); None when the rows compare
    nothing. A gap is a lead, not an error: the act may not have been fined
    then, which only the corpus can tell."""
    if period is None or period[0] == period[1] or len(rows) < 2:
        return None
    # day by day, on purpose not the guard's own arithmetic, which it measures
    first, last = max(period[0], RECORDS_FROM), period[1]
    days = [first + timedelta(days=n) for n in range((last - first).days + 1)]
    gaps: list[str] = []
    named = dict.fromkeys(r["vehicle_type"] for r in rows if r["vehicle_type"])
    for vehicle in named or [None]:  # a row for any vehicle covers them all
        own = [r for r in rows if r["vehicle_type"] in (vehicle, None)]
        bare = [
            d
            for d in days
            if not any(
                r["valid_from"] <= d.isoformat() < (r["valid_to"] or "9999")
                for r in own
            )
        ]
        for i, d in enumerate(bare):
            if i == 0 or bare[i - 1] != d - timedelta(days=1):
                gaps.append(f"{d}..{d}")
            else:
                gaps[-1] = f"{gaps[-1].split('..')[0]}..{d}"
    return gaps


POINTS_FROM = date(2025, 1, 1)  # licence points exist from this day (§17.3)
_SENTENCE_END = re.compile(r"\n|(?<!\d)\.|\.(?!\d)")  # "4.000.000" stays whole
_NO_POINTS = re.compile(r"không (?:bị )?trừ điểm", re.IGNORECASE)


def _sentences(text: str) -> list[list[tuple[str, int]]]:
    """Each non-empty sentence's amounts in order, as (kind, value)."""
    parts = _SENTENCE_END.split(text)
    return [list(parse_amounts(p).ordered) for p in parts if p.strip()]


def parse_total(text: str, as_of: date) -> dict[str, int | None] | None:
    """The total an answer states (Q7 A, rule v2): the sentence with the
    largest amount, since a total is never below a part; one rule for the
    agent and `/api/ask` (SPEC §11.6)."""
    text = unicodedata.normalize("NFC", text)
    sentences = _sentences(text)
    vnds = [[v for k, v in s if k == "vnd"] for s in sentences]
    if not any(vnds):
        return None
    top = max(v for vs in vnds for v in vs)
    at = next(i for i, vs in enumerate(vnds) if top in vs)
    vs = vnds[at]
    i = vs.index(top)
    low = vs[i - 1] if i > 0 and vs[i - 1] <= top else top
    points = next((v for k, v in sentences[at] if k == "points"), None)
    if points is None and _NO_POINTS.search(text):
        points = 0
    if points is None:
        alone = [
            v
            for s, vs_ in zip(sentences, vnds, strict=True)
            if not vs_
            for k, v in s
            if k == "points"
        ]
        points = alone[-1] if alone else None
    if points is None and as_of >= POINTS_FROM:
        points = 0
    return {"fine_min": low, "fine_max": top, "points": points}


def score_total(sample: Sample, text: str) -> float | None:
    if sample.category != "F":
        return None
    assert sample.gold_total is not None, f"{sample.id}: F sample without gold_total"
    return total_correct(parse_total(text, sample.as_of), sample.gold_total)


def evidence_recall(gold_ids: Sequence[str], seen_ids: Iterable[str]) -> float | None:
    gold = set(gold_ids)
    if not gold:
        return None
    return len(gold & set(seen_ids)) / len(gold)


def stage_times(steps: Iterable[Any]) -> dict[str, float]:
    out = dict.fromkeys(STAGES, 0.0)
    for s in steps:
        if s.kind not in out:
            raise ValueError(f"unknown step kind: {s.kind!r}")
        out[s.kind] += s.ended - s.started
    return {k: round(v, 3) for k, v in out.items()}


def _check_nck(n: int, c: int, k: int) -> None:
    if not (1 <= k <= n and 0 <= c <= n):
        raise ValueError(f"need 1 <= k <= n and 0 <= c <= n, got n={n} c={c} k={k}")


def pass_at_k(n: int, c: int, k: int) -> float:
    """Chance that at least one of k trials drawn from n succeeds."""
    _check_nck(n, c, k)
    return 1 - comb(n - c, k) / comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """Chance that all k trials drawn from n succeed (τ-bench pass^k)."""
    _check_nck(n, c, k)
    return comb(c, k) / comb(n, k)


def consistency(trials: Mapping[str, Sequence[bool | None]], k: int) -> float:
    """Mean pass^k over questions; None (an infra error) is a failed trial."""
    if not trials:
        raise ValueError("consistency needs at least one question")
    sizes = {len(t) for t in trials.values()}
    if len(sizes) != 1:
        raise ValueError(f"every question needs the same number of trials: {sizes}")
    (n,) = sizes
    scores = [pass_hat_k(n, sum(x is True for x in t), k) for t in trials.values()]
    return sum(scores) / len(scores)


def failure_class(
    *,
    status: str,
    fallback_reason: str | None,
    gold_rows: Sequence[GoldRow],
    candidate_ids: Collection[str],
    picked: Sequence[Mapping[str, Any]],
    total_ok: bool,
) -> str | None:
    """The §11.6 class of one wrong group F answer, first match wins."""
    if total_ok:
        return None
    if status == "fallback":
        return "finish_rejected" if fallback_reason == "rejected" else "fallback"
    candidates = set(candidate_ids)
    if any(r.provision_id not in candidates for r in gold_rows):
        return "gold_not_in_candidates"
    by_id = {p.get("provision_id"): p for p in picked}
    if any(r.provision_id not in by_id for r in gold_rows):
        return "not_picked"
    for r in gold_rows:
        p = by_id[r.provision_id]
        if not all(_same(p.get(k), getattr(r, k)) for k in TOTAL_KEYS):
            return "wrong_record_data"
    return "wrong_total"


@dataclass(frozen=True)
class Candidate:
    lower: float | None  # one-sided 95% lower bound of the paired difference
    usd_per_question: float


def select_config(
    results: Mapping[str, Candidate], reference: str, margin: float = -0.05
) -> str:
    """§11.4: acceptable = the reference, or lower bound above the margin;
    the cheapest acceptable wins, a cost tie goes to the reference, then by name."""
    if reference not in results:
        raise ValueError(f"reference {reference!r} not in results")
    ok = [
        name
        for name, c in results.items()
        if name == reference or (c.lower is not None and c.lower > margin)
    ]
    return min(ok, key=lambda n: (results[n].usd_per_question, n != reference, n))
