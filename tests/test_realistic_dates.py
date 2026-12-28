"""Acceptance tests: dates as real questions write them.

Authority: temporal-model §4.1 (as_of is the violation date, else today),
US-01 AC1 (no date means today), US-02 AC1 and AC2 (point-in-time, relative
dates). Signatures: question_period(question, current), has_date(question).
"""

from datetime import date

import pytest

from luatgt.retrieval.temporal import has_date, question_period

CURRENT = date(2026, 12, 28)
NOW = (CURRENT, CURRENT)


def year(y: int) -> tuple[date, date]:
    return date(y, 1, 1), date(y, 12, 31)


def day(y: int, m: int, d: int) -> tuple[date, date]:
    return date(y, m, d), date(y, m, d)


@pytest.mark.parametrize(
    "question",
    [
        "Tôi sinh năm 2010, đi xe máy vượt đèn đỏ phạt bao nhiêu?",
        "Em sn 2010 chạy xe máy bị phạt gì?",
        "Xe đời 2015 không có gương thì phạt sao?",
        "Xe sản xuất năm 2018 chở quá tải phạt bao nhiêu?",
        "Xe mua năm 2020 chưa sang tên phạt bao nhiêu?",
        "Xe đăng ký năm 2019 bị mờ biển số phạt thế nào?",
        "Bằng lái cấp năm 2015, quên mang theo thì phạt bao nhiêu?",
    ],
)
def test_year_of_a_person_vehicle_or_paper_is_no_violation_date(question: str) -> None:
    # Source: temporal-model §4.1 and US-01 AC1: no violation date means today.
    assert question_period(question, CURRENT) == NOW
    assert has_date(question) is False


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Tôi sinh năm 2000, ngày 5/6/2022 vượt đèn đỏ", day(2022, 6, 5)),
        ("Xe sản xuất năm 2018, năm 2021 chở quá tải", year(2021)),
        (
            "Bằng lái cấp năm 2015, tháng 3/2021 vượt đèn đỏ",
            (date(2021, 3, 1), date(2021, 3, 31)),
        ),
    ],
)
def test_real_violation_date_wins_over_a_descriptive_year(
    question: str, expected: tuple[date, date]
) -> None:
    # Source: temporal-model §4.1 and US-02 AC1: use the violation date.
    assert question_period(question, CURRENT) == expected
    assert has_date(question) is True


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Năm ngoái tôi vượt đèn đỏ", year(2025)),
        ("Năm trước tôi vượt đèn đỏ", year(2025)),
        ("Năm kia tôi vượt đèn đỏ", year(2024)),
        ("Tháng trước tôi vượt đèn đỏ", (date(2026, 11, 1), date(2026, 11, 30))),
        ("Hôm qua tôi vượt đèn đỏ", day(2026, 12, 27)),
        (
            "Tháng 12 năm ngoái tôi vượt đèn đỏ",
            (date(2025, 12, 1), date(2025, 12, 31)),
        ),
    ],
)
def test_relative_date_is_resolved_from_today(
    question: str, expected: tuple[date, date]
) -> None:
    # Source: US-02 AC2 (relative date).
    assert question_period(question, CURRENT) == expected
    assert has_date(question) is True


@pytest.mark.parametrize(
    ("question", "current", "expected"),
    [
        (
            "Tháng trước tôi vượt đèn đỏ",
            date(2027, 1, 15),
            (date(2026, 12, 1), date(2026, 12, 31)),
        ),
        ("Hôm qua tôi vượt đèn đỏ", date(2027, 1, 1), day(2026, 12, 31)),
    ],
)
def test_relative_date_crosses_the_year_boundary(
    question: str, current: date, expected: tuple[date, date]
) -> None:
    # Source: US-02 AC2 (relative date).
    assert question_period(question, current) == expected


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Hồi 2024 tôi vượt đèn đỏ", year(2024)),
        ("Ngày 20/12/24 tôi vượt đèn đỏ", day(2024, 12, 20)),
        ("Vượt đèn đỏ t12/2024", (date(2024, 12, 1), date(2024, 12, 31))),
        ("Vượt đèn đỏ T12/2024", (date(2024, 12, 1), date(2024, 12, 31))),
    ],
)
def test_short_date_form_is_read(question: str, expected: tuple[date, date]) -> None:
    # Source: temporal-model §4.1 and US-02 AC1.
    assert question_period(question, CURRENT) == expected
    assert has_date(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "Năm nay vượt đèn đỏ phạt bao nhiêu?",
        "Hiện nay vượt đèn đỏ phạt bao nhiêu?",
    ],
)
def test_this_year_and_now_mean_today(question: str) -> None:
    # Source: temporal-model §4.1 and US-01 AC1.
    assert question_period(question, CURRENT) == NOW


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Vượt đèn đỏ tháng 3/2021", (date(2021, 3, 1), date(2021, 3, 31))),
        ("Vượt đèn đỏ ngày 5/6/2022", day(2022, 6, 5)),
        ("Vượt đèn đỏ năm 2021", year(2021)),
        ("Mức phạt từ năm 2020 đến nay", (date(2020, 1, 1), CURRENT)),
    ],
)
def test_dates_read_today_stay_the_same(
    question: str, expected: tuple[date, date]
) -> None:
    # Source: US-02 AC1 (existing behavior).
    assert question_period(question, CURRENT) == expected
    assert has_date(question) is True


@pytest.mark.parametrize(
    "question",
    [
        "Theo Luật Trật tự, an toàn giao thông đường bộ năm 2024, phạt bao nhiêu?",
        "Nồng độ 0,25 thì phạt bao nhiêu?",
        "Đỗ xe trên đường 30/4 phạt bao nhiêu?",
    ],
)
def test_document_name_and_other_numbers_are_no_date(question: str) -> None:
    # Source: temporal-model §4.1 (existing behavior).
    assert question_period(question, CURRENT) == NOW
    assert has_date(question) is False
