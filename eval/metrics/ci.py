"""Percentile bootstrap confidence intervals (SPEC §11.4)."""

from collections.abc import Callable, Sequence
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
