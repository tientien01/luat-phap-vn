"""Percentile bootstrap confidence intervals (SPEC §11.4)."""

from collections.abc import Callable, Hashable, Iterable, Sequence
from statistics import mean
from typing import Any

import numpy as np


def bootstrap_ci[T](
    items: Sequence[T],
    statistic: Callable[[Sequence[T]], float] = mean,  # type: ignore[assignment]
    n_resamples: int = 1000,
    seed: int = 0,
    level: float = 0.95,
) -> tuple[float, float, float]:
    """(point, low, high) of `statistic` over `items`."""
    if not items:
        raise ValueError("bootstrap_ci needs at least one item")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(items), size=(n_resamples, len(items)))
    stats: list[Any] = [statistic([items[i] for i in row]) for row in idx]
    tail = (1 - level) / 2 * 100
    # nan = undefined on that resample (e.g. refusal precision with no refusals)
    low, high = np.nanpercentile(stats, [tail, 100 - tail])
    return float(statistic(items)), float(low), float(high)


def paired_bootstrap_diff(
    a: Sequence[float],
    b: Sequence[float],
    n_resamples: int = 1000,
    seed: int = 0,
    level: float = 0.95,
) -> tuple[float, float, float]:
    """(mean(a) - mean(b), low, high); a[i] and b[i] are the same sample under
    two configs, so each resample keeps the pairs together."""
    if len(a) != len(b) or not a:
        raise ValueError("paired_bootstrap_diff needs two equal, non-empty lists")
    diffs = [x - y for x, y in zip(a, b, strict=True)]
    return bootstrap_ci(diffs, n_resamples=n_resamples, seed=seed, level=level)


def provision_clusters(samples: Iterable[tuple[str, Sequence[str]]]) -> dict[str, int]:
    """Question id -> cluster: questions linked by a shared gold provision,
    transitively (§11.4); numbered by the first member in sorted id order."""
    gold = dict(samples)
    parent = {q: q for q in gold}

    def root(q: str) -> str:
        while parent[q] != q:
            parent[q] = parent[parent[q]]
            q = parent[q]
        return q

    owner: dict[str, str] = {}
    for q in sorted(gold):
        for pid in gold[q]:
            if pid in owner:
                a, b = root(owner[pid]), root(q)
                parent[max(a, b)] = min(a, b)
            else:
                owner[pid] = q
    numbers: dict[str, int] = {}
    return {q: numbers.setdefault(root(q), len(numbers)) for q in sorted(gold)}


def cluster_paired_bootstrap_diff(
    a: Sequence[float],
    b: Sequence[float],
    clusters: Sequence[Hashable],
    n_resamples: int = 1000,
    seed: int = 0,
    level: float = 0.95,
) -> tuple[float, float, float]:
    """(mean(a) - mean(b), low, high), resampling whole clusters of pairs with
    replacement: questions that share a source move together (§11.4)."""
    if len(a) != len(b) or not a:
        raise ValueError(
            "cluster_paired_bootstrap_diff needs two equal, non-empty lists"
        )
    if len(clusters) != len(a):
        raise ValueError("clusters needs one label per pair")
    diffs = np.array([x - y for x, y in zip(a, b, strict=True)], dtype=float)
    index: dict[Hashable, int] = {}
    member = np.array([index.setdefault(c, len(index)) for c in clusters])
    sums = np.bincount(member, weights=diffs, minlength=len(index))
    sizes = np.bincount(member, minlength=len(index)).astype(float)
    rng = np.random.default_rng(seed)
    draws = rng.integers(0, len(index), size=(n_resamples, len(index)))
    stats = sums[draws].sum(axis=1) / sizes[draws].sum(axis=1)
    tail = (1 - level) / 2 * 100
    low, high = np.percentile(stats, [tail, 100 - tail])
    point = sums.sum() / sizes.sum()  # the same sums as each resample
    return float(point), float(low), float(high)
