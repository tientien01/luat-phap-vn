"""Gold totals for group F, multi-violation questions (SPEC §11.6, §17.3).

Own code, not the agent's `compute_total_fine` tool, so gold and tool do not
share a source. Rules: each violation is fined separately and the fines add up
(Decree 168/2024 Art. 5(2)); from 2025-01-01 only the violation with the most
points is deducted (Art. 50(1)(b)), none when any violation also suspends the
licence (Art. 5(2)); before 2025-01-01 there are no points (null).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

POINTS_FROM = date(2025, 1, 1)


@dataclass(frozen=True)
class GoldRow:
    provision_id: str
    fine_min: int
    fine_max: int
    points: int | None
    suspension_min_months: int | None
    suspension_max_months: int | None


@dataclass(frozen=True)
class GoldTotal:
    fine_min: int
    fine_max: int
    points: int | None


def _suspends(row: GoldRow) -> bool:
    return row.suspension_max_months is not None and row.suspension_max_months > 0


def compute_total(rows: Sequence[GoldRow], as_of: date) -> GoldTotal:
    """The §17.3 total of `rows` at `as_of`; ValueError on no rows or a bad range."""
    if not rows:
        raise ValueError("no gold rows")
    for r in rows:
        if r.fine_min > r.fine_max:
            raise ValueError(f"{r.provision_id}: fine_min > fine_max")
    points: int | None
    if as_of < POINTS_FROM:
        points = None
    elif any(_suspends(r) for r in rows):
        points = 0
    else:
        points = max(r.points or 0 for r in rows)
    return GoldTotal(
        sum(r.fine_min for r in rows), sum(r.fine_max for r in rows), points
    )


def vnd(amount: int) -> str:
    """4000000 → `4.000.000` (dots as thousands separators, as the decrees)."""
    return f"{amount:,}".replace(",", ".")


def gold_answer(rows: Sequence[GoldRow], total: GoldTotal) -> str:
    """Deterministic Vietnamese answer: one sentence per row, then the total."""
    out = []
    for i, r in enumerate(rows, 1):
        text = (
            f"Lỗi {i} ({r.provision_id}): phạt tiền từ {vnd(r.fine_min)} đồng "
            f"đến {vnd(r.fine_max)} đồng"
        )
        if r.points:
            text += f", trừ {r.points} điểm giấy phép lái xe"
        if r.suspension_max_months is not None:
            low = r.suspension_min_months
            if low is None:
                low = r.suspension_max_months
            text += (
                f", tước quyền sử dụng giấy phép lái xe từ {low} đến "
                f"{r.suspension_max_months} tháng"
            )
        out.append(text + ".")
    text = (
        f"Tổng: phạt tiền từ {vnd(total.fine_min)} đồng đến {vnd(total.fine_max)} đồng"
    )
    if total.points:
        text += f"; trừ {total.points} điểm giấy phép lái xe"
    elif total.points == 0 and any(_suspends(r) for r in rows):
        text += "; không trừ điểm vì có hình thức tước giấy phép lái xe"
    out.append(text + ".")
    return " ".join(out)
