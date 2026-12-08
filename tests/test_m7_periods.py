"""Group C period scorer: order and older-period policy (plan M7 #9 (a))."""

import pytest

from eval.metrics.answer import periods_correct

GOLD = (
    "Từ 2020-01-01 đến 2025-01-01: Phạt tiền từ 80.000 đồng đến 100.000 đồng. "
    "Từ 2025-01-01: Phạt tiền từ 100.000 đồng đến 200.000 đồng."
)

OLD_NEW = (
    "Từ 01/01/2020 đến hết 31/12/2024: 80.000 đến 100.000 đồng. "
    "Từ 01/01/2025: 100.000 đến 200.000 đồng."
)
REVERSE = (
    "Hiện nay phạt từ 100.000 đồng đến 200.000 đồng. Trước đây (từ 01/01/2020 "
    "đến hết 31/12/2024) phạt từ 80.000 đồng đến 100.000 đồng."
)
OLDER_CHRONO = (
    "Từ 01/08/2016 đến hết 31/12/2019: 60.000 đến 80.000 đồng. "
    "Từ 01/01/2020 đến hết 31/12/2024: 80.000 đến 100.000 đồng. "
    "Từ 01/01/2025: 100.000 đến 200.000 đồng."
)
OLDER_REVERSE = (
    "Từ 01/01/2025: 100.000 đến 200.000 đồng. "
    "Từ 01/01/2020 đến hết 31/12/2024: 80.000 đến 100.000 đồng. "
    "Từ 01/08/2016 đến hết 31/12/2019: 60.000 đến 80.000 đồng."
)


@pytest.mark.parametrize(
    ("answer", "ok"),
    [
        (OLD_NEW, True),
        # day-before form states the 2025-01-01 change (criterion 1)
        (
            "Đến hết 31/12/2024: 80.000 đến 100.000 đồng. Sau đó: 100.000 đến 200.000 đồng.",
            True,
        ),
        (
            "Đến 31/12/2023: 80.000 đến 100.000 đồng. Từ 01/01/2024: 100.000 đến 200.000 đồng.",
            False,
        ),
        (
            "Phạt 80.000 đến 100.000 đồng, nay 100.000 đến 200.000 đồng.",
            False,
        ),  # no date
    ],
)
def test_change_date_stated_or_day_before(answer: str, ok: bool) -> None:
    # criterion 1
    assert periods_correct(answer, GOLD) is ok


def test_single_period_gold_is_none() -> None:
    # criterion 1 (unchanged)
    assert periods_correct("Phạt 4 triệu", "Phạt tiền từ 4.000.000 đồng") is None


def test_reverse_period_order_accepted() -> None:
    # criterion 2
    assert periods_correct(REVERSE, GOLD) is True


def test_swapped_amounts_rejected() -> None:
    # criterion 2
    swapped = (
        "Từ 01/01/2020 đến hết 31/12/2024: 100.000 đến 200.000 đồng. "
        "Từ 01/01/2025: 80.000 đến 100.000 đồng."
    )
    assert periods_correct(swapped, GOLD) is False


def test_reverse_does_not_reverse_amounts_inside_a_period() -> None:
    # criterion 2: max-then-min inside a period is not reverse order
    bad = (
        "Hiện nay phạt từ 200.000 đồng đến 100.000 đồng. Trước đây (từ 01/01/2020 "
        "đến hết 31/12/2024) phạt từ 100.000 đồng đến 80.000 đồng."
    )
    assert periods_correct(bad, GOLD) is False


def test_older_period_chronological() -> None:
    # criterion 3
    assert periods_correct(OLDER_CHRONO, GOLD) is True


def test_older_period_reverse() -> None:
    # criterion 3
    assert periods_correct(OLDER_REVERSE, GOLD) is True


def test_older_amounts_without_earlier_date_rejected() -> None:
    # criterion 3: extra amounts need a stated date before the gold's first start
    answer = (
        "Trước nữa: 60.000 đến 80.000 đồng. "
        "Từ 01/01/2020 đến hết 31/12/2024: 80.000 đến 100.000 đồng. "
        "Từ 01/01/2025: 100.000 đến 200.000 đồng."
    )
    assert periods_correct(answer, GOLD) is False


def test_extra_period_between_gold_periods_rejected() -> None:
    # criterion 3
    answer = (
        "Từ 01/01/2020 đến hết 31/12/2022: 80.000 đến 100.000 đồng. "
        "Từ 01/01/2023 đến hết 31/12/2024: 90.000 đến 95.000 đồng. "
        "Từ 01/01/2025: 100.000 đến 200.000 đồng."
    )
    assert periods_correct(answer, GOLD) is False


def test_extra_newer_period_after_gold_rejected() -> None:
    # criterion 3
    answer = OLD_NEW + " Từ 01/01/2027: 300.000 đến 400.000 đồng."
    assert periods_correct(answer, GOLD) is False
