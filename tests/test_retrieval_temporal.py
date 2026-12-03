"""Acceptance tests for M4 step 5."""

from datetime import date

import pytest

CURRENT = date(2026, 12, 2)
START = date(2025, 1, 1)
END = date(2026, 7, 1)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        (
            "Ngày 19/06/2020, tôi vượt đèn đỏ thì bị phạt bao nhiêu?",
            (date(2020, 6, 19),) * 2,
        ),
        ("Hồi 4/12/2016 chạy xe máy", (date(2016, 12, 4),) * 2),
        ("Vi phạm ngày 5 tháng 3 năm 2021", (date(2021, 3, 5),) * 2),
        ("Vi phạm ngày 5-3-2021", (date(2021, 3, 5),) * 2),
        ("Vi phạm tháng 3/2023", (date(2023, 3, 1), date(2023, 3, 31))),
        ("Vi phạm tháng 2 năm 2020", (date(2020, 2, 1), date(2020, 2, 29))),
        ("Vi phạm năm 2019", (date(2019, 1, 1), date(2019, 12, 31))),
        ("Mức phạt từ 01/01/2020 đến nay", (date(2020, 1, 1), CURRENT)),
        (
            "Từ năm 2020 tới giờ, mức phạt thay đổi thế nào?",
            (date(2020, 1, 1), CURRENT),
        ),
        ("Kể từ tháng 2 năm 2020 đến hiện tại", (date(2020, 2, 1), CURRENT)),
        ("So sánh 19/06/2020 và 4/12/2016", (date(2016, 12, 4), date(2020, 6, 19))),
        ("Vượt đèn đỏ thì phạt bao nhiêu?", (CURRENT, CURRENT)),
        ("Vi phạm ngày 31/02/2020", (CURRENT, CURRENT)),
        ("Vi phạm ngày 29/02/2020", (date(2020, 2, 29),) * 2),
        ("Chạy 100 km/h bị phạt 800.000 đồng à?", (CURRENT, CURRENT)),
    ],
    ids=[
        "date",
        "single-digit-day",
        "written-date",
        "hyphenated-date",
        "month",
        "written-leap-month",
        "year",
        "until-now",
        "year-until-now",
        "month-until-now",
        "unordered-dates",
        "no-date",
        "impossible-date",
        "leap-day",
        "fine-and-speed",
    ],
)
def test_question_period_parses_vietnamese_dates(
    question: str, expected: tuple[date, date]
) -> None:
    # M4 acceptance criterion 16; Interfaces (steps 3–7) and Decisions, question_period.
    from luatgt.retrieval.temporal import question_period

    assert question_period(question, CURRENT) == expected


@pytest.mark.parametrize(
    ("valid_to", "period", "expected"),
    [
        (END, (date(2024, 1, 1), date(2024, 12, 31)), False),
        (END, (date(2024, 1, 1), START), True),
        (END, (START, START), True),
        (END, (date(2026, 6, 30), date(2026, 6, 30)), True),
        (END, (END, END), False),
        (None, (CURRENT, CURRENT), True),
        (None, (date(2024, 12, 31), date(2024, 12, 31)), False),
    ],
)
def test_overlaps_inclusive_period_exclusive_valid_to(
    valid_to: date | None, period: tuple[date, date], expected: bool
) -> None:
    # M4 acceptance criterion 17; SPEC §7.2 and Interfaces (steps 3–7), overlaps.
    from luatgt.retrieval.temporal import overlaps

    assert overlaps(START, valid_to, period) is expected


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Kể từ ngày 01/01/2020 đến nay …", (date(2020, 1, 1), CURRENT)),
        ("Từ ngày 01/01/2020 đến nay", (date(2020, 1, 1), CURRENT)),
        ("(chỉ xét từ 2022 đến ngày 02/12/2026)", (date(2022, 1, 1), CURRENT)),
        ("từ 3/2021 đến 5/2023", (date(2021, 3, 1), date(2023, 5, 31))),
        ("Từ 2022 tới 2023", (date(2022, 1, 1), date(2023, 12, 31))),
        ("Mức phạt trong 2022 và 3/2021?", (CURRENT, CURRENT)),
        (
            "Theo Luật Trật tự, an toàn giao thông đường bộ năm 2024, phạt bao nhiêu?",
            (CURRENT, CURRENT),
        ),
        ("Theo nghị định này năm 2024, phạt bao nhiêu?", (CURRENT, CURRENT)),
        ("Theo Bộ luật này năm 2024, phạt bao nhiêu?", (CURRENT, CURRENT)),
        (
            "Theo Luật này; năm 2024 phạt bao nhiêu?",
            (date(2024, 1, 1), date(2024, 12, 31)),
        ),
        (
            "Theo Nghị định 100/2019/NĐ-CP, tôi vượt đèn đỏ năm 2023 thì bị phạt bao nhiêu?",
            (date(2023, 1, 1), date(2023, 12, 31)),
        ),
        ("tháng 3/0000", (CURRENT, CURRENT)),
        ("năm 0000", (CURRENT, CURRENT)),
    ],
    ids=[
        "ke-tu-ngay",
        "tu-ngay",
        "bare-start-year",
        "bare-month-range",
        "toi-bare-year",
        "bare-dates-outside-range",
        "law-title",
        "decree-title",
        "code-title",
        "sentence-boundary",
        "year-after-numbered-decree",
        "invalid-month-year",
        "invalid-year",
    ],
)
def test_question_period_distinguishes_range_dates_law_names_and_invalid_years(
    question: str, expected: tuple[date, date]
) -> None:
    # M4 round 2, accepted review finding 2: date ranges, legal titles, and year zero.
    from luatgt.retrieval.temporal import question_period

    assert question_period(question, CURRENT) == expected
