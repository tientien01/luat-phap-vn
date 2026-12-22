"""M9a step 1: gold totals of group F (contract section 1, eval/gold_total.py).

Sources: docs/product/agent.md section 17.3 (multiple-violation rules),
docs/product/evaluation.md section 11.6 (gold_total), the F contract section 1.
"""

import dataclasses
from datetime import date

import pytest

# isort: split
from eval.gold_total import POINTS_FROM, GoldRow, GoldTotal, compute_total, gold_answer

D168 = "168/2024/NĐ-CP"
D100 = "100/2019/NĐ-CP"
NEW = date(2025, 3, 10)
OLD = date(2023, 5, 1)


def _row(
    pid: str = f"{D168}#D7.K4.a",
    fine: tuple[int, int] = (4_000_000, 6_000_000),
    points: int | None = None,
    susp: tuple[int, int] | None = None,
) -> GoldRow:
    lo, hi = susp if susp else (None, None)
    return GoldRow(pid, fine[0], fine[1], points, lo, hi)


def test_points_from_is_2025_01_01() -> None:
    # agent.md 17.3: "Before 2025-01-01 there are no points"
    assert POINTS_FROM == date(2025, 1, 1)


def test_gold_row_and_total_are_frozen_with_contract_fields() -> None:
    # contract section 1: field names and order are binding
    assert [f.name for f in dataclasses.fields(GoldRow)] == [
        "provision_id",
        "fine_min",
        "fine_max",
        "points",
        "suspension_min_months",
        "suspension_max_months",
    ]
    assert [f.name for f in dataclasses.fields(GoldTotal)] == [
        "fine_min",
        "fine_max",
        "points",
    ]
    with pytest.raises(dataclasses.FrozenInstanceError):
        _row().fine_min = 1  # type: ignore[misc]


def test_fines_are_summed_min_and_max_separately() -> None:
    # agent.md 17.3: fines added, total min and total max are the sums
    rows = [
        _row(fine=(400_000, 600_000), points=2),
        _row(f"{D168}#D7.K5.b", (2_000_000, 3_000_000), 2),
        _row(f"{D168}#D6.K3.a", (800_000, 1_000_000)),
    ]
    total = compute_total(rows, NEW)
    assert (total.fine_min, total.fine_max) == (3_200_000, 4_600_000)


def test_points_are_the_maximum_not_the_sum() -> None:
    # Decree 168/2024 Art. 50(1)(b): only the violation with the most points
    rows = [_row(points=2), _row(f"{D168}#D7.K5.b", points=4), _row(f"{D168}#D6.K3.a")]
    assert compute_total(rows, NEW).points == 4


def test_points_are_zero_when_no_row_has_points() -> None:
    assert compute_total([_row(), _row(f"{D168}#D6.K3.a")], NEW).points == 0


def test_points_boundary_is_2025_01_01() -> None:
    rows = [_row(points=4), _row(f"{D168}#D6.K3.a", points=2)]
    assert compute_total(rows, date(2024, 12, 31)).points is None
    assert compute_total(rows, POINTS_FROM).points == 4


def test_points_none_before_2025_even_with_a_suspension() -> None:
    rows = [_row(susp=(10, 12)), _row(f"{D100}#D6.K3.a")]
    assert compute_total(rows, OLD).points is None


def test_suspension_makes_points_zero() -> None:
    # Decree 168/2024 Art. 5(2): only the suspension applies
    rows = [_row(points=4), _row(f"{D168}#D6.K3.a", points=2, susp=(10, 12))]
    assert compute_total(rows, NEW).points == 0


def test_suspension_with_zero_max_does_not_zero_points() -> None:
    rows = [_row(points=4), _row(f"{D168}#D6.K3.a", susp=(0, 0))]
    assert compute_total(rows, NEW).points == 4


def test_suspension_still_sums_fines() -> None:
    rows = [_row(susp=(10, 12)), _row(f"{D168}#D6.K3.a", (800_000, 1_000_000))]
    total = compute_total(rows, NEW)
    assert total == GoldTotal(4_800_000, 7_000_000, 0)


def test_empty_rows_raise_value_error() -> None:
    with pytest.raises(ValueError):
        compute_total([], NEW)


def test_fine_min_above_fine_max_raises_value_error() -> None:
    with pytest.raises(ValueError):
        compute_total([_row(fine=(6_000_000, 4_000_000))], NEW)


def test_gold_answer_one_sentence_per_row_then_total() -> None:
    # contract section 1: wording and dotted thousands separators
    rows = [
        _row(points=4),
        _row(f"{D168}#D6.K3.a", (800_000, 1_000_000), susp=None),
    ]
    total = compute_total(rows, NEW)
    text = gold_answer(rows, total)
    first = f"Lỗi 1 ({D168}#D7.K4.a): phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng"
    second = f"Lỗi 2 ({D168}#D6.K3.a): phạt tiền từ 800.000 đồng đến 1.000.000 đồng"
    assert first + ", trừ 4 điểm giấy phép lái xe" in text
    assert second in text
    assert "trừ" not in text.split("Lỗi 2")[1].split("Tổng:")[0]  # no points on row 2
    assert text.index(first) < text.index(second) < text.index("Tổng:")
    total_part = text.split("Tổng:")[1]
    assert "phạt tiền từ 4.800.000 đồng đến 7.000.000 đồng" in total_part
    assert "; trừ 4 điểm giấy phép lái xe" in total_part


def test_gold_answer_row_with_suspension_and_total_without_points() -> None:
    rows = [
        _row(points=4, susp=(10, 12)),
        _row(f"{D168}#D6.K3.a", (800_000, 1_000_000)),
    ]
    total = compute_total(rows, NEW)
    assert total.points == 0
    text = gold_answer(rows, total)
    assert (
        ", tước quyền sử dụng giấy phép lái xe từ 10 đến 12 tháng"
        in text.split("Lỗi 2")[0]
    )
    assert (
        "; không trừ điểm vì có hình thức tước giấy phép lái xe"
        in text.split("Tổng:")[1]
    )
    assert "; trừ" not in text.split("Tổng:")[1]


def test_gold_answer_total_has_no_points_clause_when_points_none() -> None:
    rows = [_row(pid=f"{D100}#D6.K3.a", fine=(400_000, 600_000))]
    total = compute_total(rows, OLD)
    assert total.points is None
    tail = gold_answer(rows, total).split("Tổng:")[1]
    assert "phạt tiền từ 400.000 đồng đến 600.000 đồng" in tail
    assert "điểm" not in tail


def test_gold_answer_total_has_no_points_clause_when_zero_without_suspension() -> None:
    rows = [_row()]
    total = compute_total(rows, NEW)
    assert total.points == 0
    tail = gold_answer(rows, total).split("Tổng:")[1]
    assert "điểm" not in tail


def test_gold_answer_is_deterministic() -> None:
    rows = [_row(points=4), _row(f"{D168}#D6.K3.a", points=2)]
    total = compute_total(rows, NEW)
    assert gold_answer(rows, total) == gold_answer(list(rows), total)
