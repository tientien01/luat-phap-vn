"""Retrieval metrics (SPEC §11.4); a retrieved item is the set of ids it covers."""

from collections.abc import Collection, Sequence


def recall_at_k(
    items: Sequence[Collection[str]], gold: Collection[str], k: int
) -> float:
    if not gold:
        raise ValueError("recall_at_k needs gold ids (exclude group E)")
    found = set().union(*items[:k])
    return len(found & set(gold)) / len(gold)


def mrr(items: Sequence[Collection[str]], gold: Collection[str]) -> float:
    if not gold:
        raise ValueError("mrr needs gold ids (exclude group E)")
    for rank, item in enumerate(items, 1):
        if any(g in item for g in gold):
            return 1 / rank
    return 0.0


def temporal_precision(valid: Sequence[bool]) -> float | None:
    return sum(valid) / len(valid) if valid else None
