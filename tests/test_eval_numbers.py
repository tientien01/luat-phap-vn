"""Answer number parser tests (SPEC §11.4 "Answer number parsing", plan M3)."""

import pytest

# isort: split
from eval.metrics.numbers import Amounts, parse_amounts


def _a(
    vnd: tuple[int, ...] = (),
    months: tuple[int, ...] = (),
    points: tuple[int, ...] = (),
) -> Amounts:
    return Amounts(frozenset(vnd), frozenset(months), frozenset(points), ())


CASES = [
    # VND, single amounts
    ("800.000 đồng", _a(vnd=(800_000,))),
    ("800 nghìn", _a(vnd=(800_000,))),
    ("800 ngàn", _a(vnd=(800_000,))),
    ("0,8 triệu", _a(vnd=(800_000,))),
    ("1,5 triệu đồng", _a(vnd=(1_500_000,))),
    ("2 tỷ", _a(vnd=(2_000_000_000,))),
    # VND ranges: both ends; a trailing unit applies to both
    ("từ 4.000.000 đồng đến 6.000.000 đồng", _a(vnd=(4_000_000, 6_000_000))),
    (
        "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng",
        _a(vnd=(4_000_000, 6_000_000)),
    ),
    ("4-6 triệu", _a(vnd=(4_000_000, 6_000_000))),
    ("4 đến 6 triệu", _a(vnd=(4_000_000, 6_000_000))),
    # months
    ("từ 01 tháng đến 03 tháng", _a(months=(1, 3))),
    ("từ 10 đến 12 tháng", _a(months=(10, 12))),
    (
        "tước quyền sử dụng giấy phép lái xe từ 10 tháng đến 12 tháng",
        _a(months=(10, 12)),
    ),
    # points
    ("trừ 04 điểm", _a(points=(4,))),
    ("trừ điểm giấy phép lái xe 06 điểm", _a(points=(6,))),
    ("trừ điểm giấy phép lái xe 04 điểm", _a(points=(4,))),
    # numbers without a unit are ignored
    ("Điều 6", _a()),
    ("khoản 2", _a()),
    ("năm 2024", _a()),
    ("theo khoản 2 Điều 6 Nghị định ban hành năm 2024", _a()),
    # a full answer mixing kinds
    (
        (
            "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng, tước quyền sử dụng "
            "giấy phép lái xe từ 10 tháng đến 12 tháng (khoản 2 Điều 6)."
        ),
        _a(vnd=(4_000_000, 6_000_000), months=(10, 12)),
    ),
]


@pytest.mark.parametrize("text,expected", CASES, ids=[c[0][:40] for c in CASES])
def test_parse_amounts_phrasings(text: str, expected: Amounts) -> None:
    assert parse_amounts(text) == expected


def test_malformed_dot_groups_go_to_malformed_not_vnd() -> None:
    got = parse_amounts("12.000.0000 đồng")
    assert got.vnd == frozenset()
    assert any("12.000.0000" in m for m in got.malformed)


def test_empty_text_gives_empty_amounts() -> None:
    assert parse_amounts("") == _a()
