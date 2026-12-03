"""Bootstrap CI tests (SPEC §11.4: 95% CIs, 1,000 resamples; plan M3)."""

from statistics import mean, median

import pytest

# isort: split
from eval.metrics.ci import bootstrap_ci

DATA = [0.0, 1.0, 1.0, 0.0, 1.0, 1.0, 1.0, 0.0, 1.0, 1.0]


def test_point_equals_statistic() -> None:
    point, _, _ = bootstrap_ci(DATA)
    assert point == pytest.approx(mean(DATA))


def test_low_le_point_le_high() -> None:
    point, low, high = bootstrap_ci(DATA)
    assert low <= point <= high
    assert low < high


def test_all_equal_input_gives_zero_width_interval() -> None:
    assert bootstrap_ci([0.7] * 10) == pytest.approx((0.7, 0.7, 0.7))


def test_same_seed_same_result() -> None:
    assert bootstrap_ci(DATA, seed=3) == bootstrap_ci(DATA, seed=3)


def test_empty_input_raises_value_error() -> None:
    with pytest.raises(ValueError):
        bootstrap_ci([])


def test_custom_statistic() -> None:
    data = [1.0, 2.0, 3.0, 10.0, 100.0]
    point, low, high = bootstrap_ci(data, statistic=median)
    assert point == 3.0
    assert low <= point <= high
    assert min(data) <= low and high <= max(data)


def test_higher_level_is_not_narrower() -> None:
    _, low90, high90 = bootstrap_ci(DATA, level=0.90)
    _, low99, high99 = bootstrap_ci(DATA, level=0.99)
    assert low99 <= low90 and high90 <= high99
