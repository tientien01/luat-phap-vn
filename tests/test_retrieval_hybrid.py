"""Acceptance tests for M4 step 4."""

from collections.abc import Collection, Sequence

import numpy as np
import pytest


class FixedEmbedder:
    name = "fixed-query"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.array([[3.0, 4.0] for _ in texts], dtype=np.float32)


class FixedRanking:
    def __init__(self, ranking: list[int]) -> None:
        self.ranking = ranking
        self.calls: list[tuple[str, int, Collection[int] | None]] = []

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        self.calls.append((query, k, allowed))
        return self.ranking[:k]


def test_rrf_sums_reciprocal_ranks_and_breaks_ties_by_index() -> None:
    # M4 acceptance criterion 11; Interfaces (steps 3–7), rrf.
    from luatgt.retrieval.hybrid import rrf

    assert rrf([[0, 1, 2], [2, 0]]) == [0, 2, 1]
    assert rrf([[2, 0], [0, 2]]) == [0, 2]
    # With k=1, a single first place beats two fourth places.
    rankings = [[0, 2, 5, 1], [3, 4, 6, 1]]
    assert rrf(rankings) == [1, 0, 3, 2, 4, 5, 6]
    assert rrf(rankings, k=1) == [0, 3, 1, 2, 4, 5, 6]


def test_bm25_excludes_zero_scores_and_applies_allowed_ties_and_k() -> None:
    # M4 acceptance criterion 12; SPEC §7.2 and Interfaces (steps 3–7), Bm25.search.
    from luatgt.retrieval.hybrid import Bm25

    bm25 = Bm25(
        ["xe máy", "đèn đỏ", "xe máy", "xe xe xe máy", "cầu đường"], tokenize=str.split
    )
    assert bm25.search("xe", k=4) == [3, 0, 2]
    assert bm25.search("xe", k=2) == [3, 0]
    assert bm25.search("xe", k=4, allowed={1, 2, 4}) == [2]
    assert bm25.search("xe", k=4, allowed=set()) == []


def test_dense_orders_by_dot_product_with_allowed_and_index_ties() -> None:
    # M4 acceptance criterion 13; Interfaces (steps 3–7), Dense.search.
    from luatgt.retrieval.hybrid import Dense

    vectors = np.array([[0, 2], [3, 4], [3, 4], [6, 0]], dtype=np.float32)
    dense = Dense(vectors, FixedEmbedder())
    assert dense.search("xe máy", k=4) == [1, 2, 3, 0]
    assert dense.search("xe máy", k=2, allowed={0, 2, 3}) == [2, 3]
    assert dense.search("xe máy", k=2, allowed=set()) == []


def test_hybrid_fuses_both_top_k_rankings_and_caps_results() -> None:
    # M4 acceptance criterion 14; SPEC §7.2 and Interfaces (steps 3–7), hybrid.
    from luatgt.retrieval.hybrid import hybrid

    dense = FixedRanking([2, 0, 1, 3])
    bm25 = FixedRanking([3, 0, 2, 1])
    allowed = {0, 1, 2, 3}
    assert hybrid("xe máy", bm25, dense, k=3, allowed=allowed) == [2, 0, 3]
    assert dense.calls == bm25.calls == [("xe máy", 3, allowed)]


def test_tokenize_lowercases_joins_compounds_and_drops_punctuation() -> None:
    # M4 acceptance criterion 15; SPEC §7.2 and Interfaces (steps 3–7), tokenize.
    pytest.importorskip("pyvi")
    from luatgt.retrieval.hybrid import tokenize

    tokens = tokenize("Đèn đỏ, ĐÈN ĐỎ?")
    assert "đèn_đỏ" in tokens
    assert all(token == token.lower() for token in tokens)
    assert all("?" not in token and "," not in token for token in tokens)
