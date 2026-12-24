"""Agent eval metrics (SPEC §11.6; plan m9a step 6, Interface): total fine
accuracy, evidence recall, stage times, pass@k / pass^k, failure classes and
the §11.4 configuration choice. Pure functions: no LLM, no network."""

from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from math import comb
from typing import Any

from eval.gold_total import GoldRow, GoldTotal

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
