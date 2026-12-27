"""Builder unit tests for benchmark v3 group F (plan M9a step 1)."""

from collections import Counter
from datetime import date
from pathlib import Path

import pytest

# isort: split
from eval.build_dataset import parse_row_edit, take_per_split
from eval.draft_multi import (
    MAX_REUSE,
    PERIODS,
    allocate,
    clause_pools,
    eligible,
    plan,
    pool_sizes,
    prompt,
)
from eval.gold_total import GoldRow, GoldTotal, compute_total, gold_answer, vnd
from eval.schema import Sample, load_samples
from eval.split import clause_key
from luatgt.ingest.extract import Violation, load_violations

ROOT = Path(__file__).resolve().parents[1]
VIOLATIONS = ROOT / "data/processed/violations.jsonl"
V2 = ROOT / "eval/data/luatgt-temporalqa-v2.jsonl"


def test_vnd_uses_dots() -> None:
    assert vnd(4_000_000) == "4.000.000"
    assert vnd(500) == "500"


def test_gold_answer_suspension_zeroes_points() -> None:
    rows = (
        GoldRow("x#D6.K4.a", 4_000_000, 6_000_000, 4, None, None),
        GoldRow("x#D6.K9.b", 400_000, 600_000, None, 10, 12),
    )
    total = compute_total(rows, date(2025, 3, 10))
    assert total == GoldTotal(4_400_000, 6_600_000, 0)
    assert gold_answer(rows, total) == (
        "Lỗi 1 (x#D6.K4.a): phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng, trừ 4 "
        "điểm giấy phép lái xe. Lỗi 2 (x#D6.K9.b): phạt tiền từ 400.000 đồng đến "
        "600.000 đồng, tước quyền sử dụng giấy phép lái xe từ 10 đến 12 tháng. "
        "Tổng: phạt tiền từ 4.400.000 đồng đến 6.600.000 đồng; không trừ điểm vì "
        "có hình thức tước giấy phép lái xe."
    )


def test_allocate_largest_remainder() -> None:
    assert allocate(44, [3, 5, 8, 12, 16]) == [3, 5, 8, 12, 16]
    assert sum(allocate(10, [3, 5, 8, 12, 16])) == 10
    assert allocate(22, [18, 18, 8]) == [9, 9, 4]


def test_parse_row_edit_keys() -> None:
    assert parse_row_edit("fine_min=4.000.000, points=none, suspension=10-12") == {
        "fine_min": 4_000_000,
        "points": None,
        "suspension_min_months": 10,
        "suspension_max_months": 12,
    }
    assert parse_row_edit("suspension=none") == {
        "suspension_min_months": None,
        "suspension_max_months": None,
    }
    for bad in ("fine=1", "points=x", "suspension=10", "points=1, points=2"):
        with pytest.raises(ValueError):
            parse_row_edit(bad)


def test_parse_row_edit_provision() -> None:
    assert parse_row_edit("provision=168/2024/NĐ-CP#D22.K3.c, points=4") == {
        "provision_id": "168/2024/NĐ-CP#D22.K3.c",
        "points": 4,
    }
    assert parse_row_edit("provision=100/2019/NĐ-CP#D24.K8a")["provision_id"] == (
        "100/2019/NĐ-CP#D24.K8a"
    )
    for bad in ("provision=D22.K3.c", "provision=168/2024/NĐ-CP#D22", "provision="):
        with pytest.raises(ValueError):
            parse_row_edit(bad)


def _s(sid: str, split: str) -> Sample:
    return Sample(sid, "q", date(2026, 1, 1), ("a",), "g", "A", None, split, "legal")


def test_take_per_split_names_the_short_split() -> None:
    got, problems = take_per_split([_s("F003", "dev"), _s("F001", "dev")], 1)
    assert [s.id for s in got] == ["F001"]
    assert problems == ["split test: 0 kept drafts, want 1"]


@pytest.mark.skipif(not VIOLATIONS.exists(), reason="needs data/processed")
def test_real_data_mix_and_pools() -> None:
    violations = load_violations(VIOLATIONS)
    base = load_samples(V2)
    current = date(2026, 12, 23)
    plans, problems = plan(violations, base, current)
    assert problems == []
    for split in ("dev", "test"):
        own = [p for p in plans if p.split == split]
        assert Counter(len(p.records) for p in own) == {2: 18, 3: 18, 4: 8}
        assert [sum(p.period == q for p in own) for q in PERIODS] == [3, 5, 8, 12, 16]
        use = Counter(clause_key(v.provision_id) for p in own for v in p.records)
        assert max(use.values()) <= MAX_REUSE
    for p in plans:
        text = prompt(p)
        assert all(vnd(v.fine_min or 0) not in text for v in p.records)
    sizes = pool_sizes(violations, base, current)
    assert len(sizes) == len(PERIODS) * 4 and min(sizes.values()) >= 3


def _v(pid: str, vehicle: str, start: date, end: date | None = None) -> Violation:
    return Violation(
        pid,
        pid.split("#")[0],
        vehicle,
        f"Hành vi {pid}",
        100_000,
        200_000,
        None,
        None,
        None,
        (),
        (pid,),
        start,
        end,
    )


def test_clause_pools_balance_each_cell_and_keep_pins() -> None:
    d168 = "168/2024/NĐ-CP"
    day = date(2025, 1, 1)
    records = [_v(f"{d168}#D7.K{i}.a", "motorbike", day) for i in range(1, 11)]
    records += [_v(f"{d168}#D6.K{i}.a", "car", day) for i in range(1, 8)]
    pinned = Sample(
        "A001",
        "q",
        date(2026, 1, 1),
        (f"{d168}#D7.K1.b", f"{d168}#D7.K2.b"),
        "g",
        "A",
        "motorbike",
        "dev",
        "legal",
    )
    current = date(2026, 12, 23)
    for seed in range(5):
        pools = clause_pools(records, [pinned], seed, current)
        assert pools[f"{d168}#D7.K1"] == pools[f"{d168}#D7.K2"] == "dev"
        for prefix, n in (("D7", 10), ("D6", 7)):
            keys = [k for k in pools if f"#{prefix}." in k]
            dev = sum(pools[k] == "dev" for k in keys)
            assert len(keys) == n and abs(dev - (n - dev)) <= 1
    assert clause_pools(records, [pinned], 3, current) == clause_pools(
        records, [pinned], 3, current
    )


def test_amount_filter_drops_money_only() -> None:
    day = date(2025, 1, 1)
    speed = _v("x#D7.K4.a", "car", day)
    money = _v("x#D7.K5", "car", day)
    speed = Violation(
        **{**speed.__dict__, "behavior_text": "Chạy quá tốc độ 1.000 km/h"}
    )
    money = Violation(
        **{
            **money.__dict__,
            "behavior_text": "Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng",
        }
    )
    assert eligible(speed) and not eligible(money)


def test_clean_question_joins_lines_and_drops_label_and_quotes() -> None:
    from eval.draft_multi import clean_question

    assert clean_question('Câu hỏi: "Tôi đi xe máy\n vượt đèn đỏ thì sao?"') == (
        "Tôi đi xe máy vượt đèn đỏ thì sao?"
    )
    assert clean_question("  Phạt bao nhiêu?  \n") == "Phạt bao nhiêu?"


@pytest.mark.parametrize(
    ("text", "money"),
    [
        ("phạt 300.000 đồng", True),
        ("phạt 300000 đồng", True),
        ("phạt 5 triệu đồng", True),
        ("phạt 300.000đ", True),
        ("chạy quá 20 km/h", False),
        ("vượt quá 50 miligam/100 mililít máu", False),
        ("vượt trên 10% đến 20%", False),
        ("chở từ 03 người trở lên đối với xe", False),
        ("trừ 02 điểm", False),
    ],
)
def test_amount_filter_forms(text: str, money: bool) -> None:
    v = _v("x#D7.K4.a", "car", date(2025, 1, 1))
    assert eligible(Violation(**{**v.__dict__, "behavior_text": text})) is not money
