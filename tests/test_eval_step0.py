"""Step 0 scoring helpers (plan M9a step 2): group C gold parsing, period
merge, suffix match, rank metrics, summary gate."""

import pytest

from eval.step0 import (
    Outcome,
    c_correct,
    gold_ranges,
    merge,
    rank_of,
    ranking,
    summarize,
)

TWO = (
    "Từ 2022-01-01 đến hết 2024-12-31: Phạt tiền từ 800.000 đồng đến "
    "1.000.000 đồng. Từ 2025-01-01 đến 2026-12-02: Phạt tiền từ 4.000.000 "
    "đồng đến 6.000.000 đồng."
)


def test_gold_ranges_reads_each_period_in_order() -> None:
    assert gold_ranges(TWO) == [(800_000, 1_000_000), (4_000_000, 6_000_000)]
    open_end = "Từ 2020-01-01 đến 2025-01-01: Phạt tiền từ 400.000 đồng đến 600.000 đồng. Từ 2025-01-01: Phạt tiền từ 600.000 đồng đến 800.000 đồng."
    assert gold_ranges(open_end) == [(400_000, 600_000), (600_000, 800_000)]
    assert gold_ranges("KHÔNG TÌM THẤY QUY ĐỊNH") == []


def test_merge_joins_consecutive_equal_periods_only() -> None:
    assert merge([(1, 2), (1, 2), (3, 4), (1, 2)]) == [(1, 2), (3, 4), (1, 2)]


def test_c_correct_allows_older_extra_periods_only() -> None:
    gold = [(2, 3), (5, 6)]
    assert c_correct([(2, 3), (5, 6)], gold)
    assert c_correct([(1, 1), (2, 3), (2, 3), (5, 6)], gold)
    assert not c_correct([(2, 3)], gold)
    assert not c_correct([(2, 3), (5, 6), (7, 8)], gold)  # a newer extra period
    assert not c_correct([(2, 3)], [])


def test_rank_of_is_one_based_and_none_when_absent() -> None:
    cands = [{"provision_id": "a"}, {"provision_id": "b"}]
    assert rank_of(cands, {"b"}) == 2
    assert rank_of(cands, {"z"}) is None


def test_ranking_metrics() -> None:
    m = ranking([1, 3, None, 7])
    assert m["hit@1"] == 0.25
    assert m["recall@5"] == 0.5
    assert m["recall@20"] == 0.75
    assert m["mrr"] == pytest.approx((1 + 1 / 3 + 1 / 7) / 4)
    assert ranking([]) == {"n": 0}


def test_summary_gate_and_failure_counts() -> None:
    ok = [Outcome(f"F{i}", "F", True, ranks=[1]) for i in range(19)]
    miss = Outcome("C1", "C", False, failure="not_in_candidates", ranks=[None])
    s = summarize([*ok, miss], negatives=[0.1])
    assert s["A"]["correct"] == 19 and s["A"]["total"] == 20
    assert s["A"]["passed"]  # 95% exactly passes
    assert s["A"]["failures"] == {"not_in_candidates": 1}
    assert s["A"]["by_group"] == {"C": "0/1", "F": "19/19"}
    assert not summarize([*ok[:18], miss], [])["A"]["passed"]
    assert not summarize([], [])["A"]["passed"]
