"""Acceptance tests for M4 step 7."""

from collections.abc import Sequence
from datetime import date
from pathlib import Path


class LookupReranker:
    def __init__(self, name: str, scores: dict[tuple[str, str], float]) -> None:
        self.name = name
        self.scores = scores
        self.calls: list[tuple[str, tuple[str, ...]]] = []

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        self.calls.append((query, tuple(texts)))
        return [self.scores[(query, text)] for text in texts]


def test_rerank_sorts_by_score_then_input_order_and_cuts_to_k() -> None:
    # M4 acceptance criterion 20; SPEC §7.2 and Interfaces (steps 3–7), rerank.
    from luatgt.ingest.index import Chunk
    from luatgt.retrieval.rerank import rerank

    doc_id = "168/2024/NĐ-CP"
    start = date(2025, 1, 1)
    chunks = [
        Chunk(f"{pid}@2025-01-01", text, doc_id, (pid,), start, None)
        for pid, text in [
            (f"{doc_id}#D6.K1.a", "Không chấp hành hiệu lệnh của biển báo hiệu;"),
            (
                f"{doc_id}#D6.K5.e",
                "Lắp đặt thiết bị phát tín hiệu ưu tiên trái quy định;",
            ),
            (f"{doc_id}#D6.K2.a", "Dừng xe, đỗ xe trên cầu;"),
            (f"{doc_id}#D6.K15.a", "Tịch thu thiết bị phát tín hiệu ưu tiên;"),
        ]
    ]
    query = "Lắp đặt thiết bị phát tín hiệu ưu tiên bị phạt thế nào?"
    scorer = LookupReranker(
        "fixture",
        {(query, chunk.text): score for chunk, score in zip(chunks, [0, 2, 2, 3])},
    )

    assert rerank(query, chunks, scorer, k=4) == [
        chunks[3],
        chunks[1],
        chunks[2],
        chunks[0],
    ]
    assert rerank(query, chunks, scorer, k=2) == [chunks[3], chunks[1]]


def test_cached_reranker_scores_only_misses_and_persists_by_model_name(
    tmp_path: Path,
) -> None:
    # M4 acceptance criterion 21; Interfaces (steps 3–7), CachedReranker.
    from luatgt.retrieval.rerank import CachedReranker

    path = tmp_path / "scores.json"
    query = "Mức phạt vượt đèn đỏ?"
    other_query = "Mức phạt khi đi xe máy?"
    red_light = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;"
    bridge = "Dừng xe, đỗ xe trên cầu;"
    inner = LookupReranker("model-a", {(query, red_light): 0.9, (query, bridge): 0.2})
    cache = CachedReranker(inner, path)

    assert cache.score(query, [red_light]) == [0.9]
    assert cache.score(query, [red_light]) == [0.9]
    assert inner.calls == [(query, (red_light,))]
    assert cache.score(query, [bridge, red_light]) == [0.2, 0.9]
    assert inner.calls == [(query, (red_light,)), (query, (bridge,))]
    assert path.is_file()

    same_name = LookupReranker("model-a", {(other_query, red_light): 0.6})
    reopened = CachedReranker(same_name, path)
    assert reopened.score(query, [red_light, bridge]) == [0.9, 0.2]
    assert same_name.calls == []
    assert reopened.score(other_query, [red_light]) == [0.6]
    assert same_name.calls == [(other_query, (red_light,))]

    other_model = LookupReranker("model-b", {(query, red_light): 0.4})
    assert CachedReranker(other_model, path).score(query, [red_light]) == [0.4]
    assert other_model.calls == [(query, (red_light,))]


def test_bge_reranker_name_ends_with_max1024() -> None:
    # M4 round 2, accepted review finding 5: the cache identity includes the limit.
    from luatgt.retrieval.rerank import BgeReranker

    assert BgeReranker.name.endswith("#max1024")
