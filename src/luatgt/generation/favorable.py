"""More-favorable-law note (temporal-model §4.4, US-02 AC3; plan m8 A9):
a rule applied to a past day whose behavior is fined less today gets the note.
Deterministic: the same behavior today is found by word overlap, no LLM call."""

from collections.abc import Sequence
from datetime import date
from functools import cache

from luatgt.generation.citations import parse_citations
from luatgt.generation.verify import _related, raw_ids
from luatgt.ingest.extract import Violation
from luatgt.retrieval.hybrid import tokenize

NOTE = (
    "Quy định hiện hành có mức phạt nhẹ hơn; theo nguyên tắc áp dụng quy định "
    "có lợi cho người vi phạm, nên hỏi ý kiến cơ quan có thẩm quyền."
)
# Jaccard with the best match; 57 true dev pairs score >= 0.50 (plan m8 A9)
MIN_OVERLAP = 0.45


def cited_records(text: str, records: Sequence[Violation]) -> list[Violation]:
    """The records `text` cites: a context record the answer does not use
    must not trigger the note, and an answer citing nothing gets none."""
    ids = parse_citations(text) + raw_ids(text)
    return [r for r in records if any(_related(p, r.provision_id) for p in ids)]


@cache  # records are fixed per process, so the cache is bounded by them
def _words(text: str) -> frozenset[str]:
    return frozenset(tokenize(text))


def prepare(records: Sequence[Violation]) -> None:
    """Tokenize every behavior once, so no request pays the pyvi cost."""
    for r in records:
        _words(r.behavior_text)


def _overlap(a: str, b: str) -> float:
    x, y = _words(a), _words(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def same_act(
    r: Violation, records: Sequence[Violation], at_least: float
) -> Violation | None:
    """The record of `records` worded most like `r`, if alike enough."""
    best = max(
        records, key=lambda o: _overlap(r.behavior_text, o.behavior_text), default=None
    )
    if best is None or _overlap(r.behavior_text, best.behavior_text) < at_least:
        return None
    return best


def lighter_today(
    cited: Sequence[Violation], records: Sequence[Violation], today: date
) -> bool:
    """True when a `cited` record no longer valid `today` is strictly heavier
    than the most similar same-vehicle record valid today: a lower maximum
    fine, a minimum and a suspension no higher (None counts as 0)."""
    now = [
        r
        for r in records
        if r.valid_from <= today and (r.valid_to is None or r.valid_to > today)
    ]
    for c in cited:
        if c.fine_max is None or c.valid_to is None or c.valid_to > today:
            continue
        same = [r for r in now if r.vehicle_type == c.vehicle_type]
        if not same:
            continue
        best = max(same, key=lambda r: _overlap(c.behavior_text, r.behavior_text))
        if (
            _overlap(c.behavior_text, best.behavior_text) >= MIN_OVERLAP
            and best.fine_max is not None
            and best.fine_max < c.fine_max
            and (best.fine_min or 0) <= (c.fine_min or 0)
            and (best.suspension_max_months or 0) <= (c.suspension_max_months or 0)
        ):
            return True
    return False
