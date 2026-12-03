"""Hybrid retrieval: BM25 over pyvi tokens and dense bge-m3, fused by RRF
(SPEC §7.2 step 2b, plan M4 step 4)."""

import importlib
from collections.abc import Callable, Collection, Sequence
from typing import Protocol

import numpy as np

Tokenize = Callable[[str], list[str]]


class Embedder(Protocol):
    name: str

    def encode(self, texts: Sequence[str]) -> np.ndarray: ...


def tokenize(text: str) -> list[str]:
    """Vietnamese word segmentation: compounds joined by `_` ("đèn_đỏ")."""
    vi = importlib.import_module("pyvi.ViTokenizer")  # loads a CRF model
    return [t for t in vi.tokenize(text.lower()).split() if any(c.isalnum() for c in t)]


def _top(
    scores: np.ndarray, k: int, allowed: Collection[int] | None, positive: bool
) -> list[int]:
    idx = (
        np.arange(len(scores))
        if allowed is None
        else np.array(sorted(allowed), dtype=np.int64)  # int even when empty
    )
    if positive:
        idx = idx[scores[idx] > 0]
    order = np.argsort(-scores[idx], kind="stable")[:k]  # ties by index
    return [int(i) for i in idx[order]]


def rrf(rankings: Sequence[Sequence[int]], k: int = 60) -> list[int]:
    """Reciprocal rank fusion; ranks from 1, ties by lower index."""
    score: dict[int, float] = {}
    for ranking in rankings:
        for rank, i in enumerate(ranking, 1):
            score[i] = score.get(i, 0.0) + 1 / (k + rank)
    return sorted(score, key=lambda i: (-score[i], i))


class Bm25:
    def __init__(self, texts: Sequence[str], tokenize: Tokenize = tokenize) -> None:
        bm25s = importlib.import_module("bm25s")
        self.tokenize = tokenize
        self.size = len(texts)
        self._index = bm25s.BM25()
        self._index.index([tokenize(t) for t in texts], show_progress=False)

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        tokens = self.tokenize(query)
        known = [t for t in tokens if t in self._index.vocab_dict]
        if not known:
            return []
        scores = np.asarray(self._index.get_scores(known), dtype=np.float64)
        return _top(scores, k, allowed, positive=True)


class Dense:
    def __init__(self, vectors: np.ndarray, embedder: Embedder) -> None:
        self.vectors = vectors
        self.embedder = embedder

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        scores = self.vectors @ self.embedder.encode([query])[0]
        return _top(np.asarray(scores, dtype=np.float64), k, allowed, positive=False)


def hybrid(
    query: str,
    bm25: Bm25,
    dense: Dense,
    k: int = 30,
    allowed: Collection[int] | None = None,
) -> list[int]:
    return rrf([dense.search(query, k, allowed), bm25.search(query, k, allowed)])[:k]
