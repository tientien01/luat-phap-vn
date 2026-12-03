"""Retrieval metric tests: Recall@k, MRR, Temporal Precision (plan M3)."""

from eval.metrics.retrieval import mrr, recall_at_k, temporal_precision

ITEMS = [{"a"}, {"x", "b"}, {"c"}, {"d"}]


def test_recall_at_k_share_of_gold_in_first_k() -> None:
    assert recall_at_k(ITEMS, {"a", "c"}, 1) == 0.5
    assert recall_at_k(ITEMS, {"a", "c"}, 2) == 0.5
    assert recall_at_k(ITEMS, {"a", "c"}, 3) == 1.0


def test_recall_at_k_item_covering_several_ids() -> None:
    assert recall_at_k([{"a", "b"}], {"a", "b"}, 1) == 1.0


def test_recall_at_k_zero_when_nothing_found() -> None:
    assert recall_at_k(ITEMS, {"z"}, 4) == 0.0


def test_mrr_first_item_holding_gold() -> None:
    assert mrr(ITEMS, {"b", "c"}) == 0.5
    assert mrr(ITEMS, {"a"}) == 1.0


def test_mrr_zero_when_no_gold_retrieved() -> None:
    assert mrr(ITEMS, {"z"}) == 0.0
    assert mrr([], {"a"}) == 0.0


def test_temporal_precision_share_valid() -> None:
    assert temporal_precision([True, False, True, True]) == 0.75


def test_temporal_precision_none_when_empty() -> None:
    assert temporal_precision([]) is None
