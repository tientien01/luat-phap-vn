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
# Jaccard of pyvi word sets with the best match; below it is another behavior
MIN_OVERLAP = 0.5


def cited_records(text: str, records: Sequence[Violation]) -> list[Violation]:
    """The records `text` cites; all of them when it cites none, since a
    context record the answer does not use must not trigger the note."""
    ids = parse_citations(text) + raw_ids(text)
    if not ids:
        return list(records)
    return [r for r in records if any(_related(p, r.provision_id) for p in ids)]


@cache  # records are fixed per process, so the cache is bounded by them
def _words(text: str) -> frozenset[str]:
    return frozenset(tokenize(text))


def _overlap(a: str, b: str) -> float:
    x, y = _words(a), _words(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def lighter_today(
    cited: Sequence[Violation], records: Sequence[Violation], today: date
) -> bool:
    """True when a `cited` record no longer valid `today` has a lighter
    maximum fine in the most similar same-vehicle record valid today."""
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
        ):
            return True
    return False
