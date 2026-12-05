"""Acceptance tests for the vehicle-type filter in M6a step 1b."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING, cast

import numpy as np
import pytest

from eval.baselines.e import CONFIGS, E
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import K_CANDIDATES, Pipeline
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Bm25, Dense

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence

CURRENT = date(2025, 1, 1)
D168 = "168/2024/NĐ-CP"
D100 = "100/2019/NĐ-CP"
QUESTION = "Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?"
RED_LIGHT = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
REWRITE = f"Mức phạt xe máy: {RED_LIGHT}"


class Search:
    def __init__(self, ranking: Sequence[int]) -> None:
        self.ranking = ranking
        self.searched: list[tuple[str, tuple[int, ...]]] = []

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        candidates = tuple(i for i in self.ranking if allowed is None or i in allowed)
        self.searched.append((query, candidates))
        return list(candidates[:k])


class FixedEmbedder:
    name = "fixture-embedder"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.array([(1.0, 0.0) for _ in texts], dtype=np.float32)


class FixedReranker:
    name = "fixture-reranker"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [0.9] * len(texts)


def _chunk(
    document: str,
    provision: str,
    text: str,
    *,
    valid_from: date = CURRENT,
    valid_to: date | None = None,
) -> Chunk:
    provision_id = f"{document}#{provision}"
    return Chunk(provision_id, text, document, (provision_id,), valid_from, valid_to)


def _violation(chunk: Chunk, vehicle: str | None) -> Violation:
    (provision_id,) = chunk.provision_ids
    return Violation(
        provision_id=provision_id,
        document_id=chunk.document_id,
        vehicle_type=vehicle,
        behavior_text=chunk.text,
        fine_min=None,
        fine_max=None,
        suspension_min_months=None,
        suspension_max_months=None,
        points_deducted=None,
        other_penalties=(),
        source_ids=chunk.provision_ids,
        valid_from=chunk.valid_from,
        valid_to=chunk.valid_to,
    )


MOTORBIKE = _chunk(D168, "D7.K7.c", RED_LIGHT)
TRACTOR = _chunk(D168, "D8.K7.c", RED_LIGHT)
RAILWAY = _chunk(D100, "D47.K5", "Vi phạm quy định tại đường ngang")
OTHER_DECREE = _chunk(D100, "D8.K1", "Quy định tại Điều 8")
RECORDS = (
    _violation(MOTORBIKE, "motorbike"),
    _violation(TRACTOR, "tractor"),
    _violation(RAILWAY, None),
)


def _understanding(vehicle: str | None) -> FakeChat:
    reply = json.dumps(
        {"intent": "fine_lookup", "vehicle_type": vehicle, "rewritten_query": REWRITE}
    )
    return FakeChat(lambda _: reply)


def _pipeline(chunks: Sequence[Chunk], dense: Search | None = None) -> Pipeline:
    return Pipeline(
        chat=FakeChat(lambda _: REFUSAL),
        chunks=chunks,
        dense=cast(Dense, dense if dense is not None else Search(range(len(chunks)))),
        records=RECORDS,
        understand_chat=_understanding("motorbike"),
    )


def test_vehicle_filter_defaults_off() -> None:
    # Task card criterion 1, M6a backend plan Progress step 1b.
    chunks = (TRACTOR, MOTORBIKE, RAILWAY)
    pipeline = _pipeline(chunks)

    assert pipeline.answer(QUESTION, CURRENT).ranked == chunks
    assert pipeline.vehicle_filter is False


@pytest.mark.parametrize("hybrid", [False, True], ids=["dense", "hybrid"])
@pytest.mark.parametrize("mode", ["question", "rewritten", "both"])
def test_vehicle_filter_keeps_matching_and_unknown_articles(
    hybrid: bool, mode: str
) -> None:
    # Task card criterion 2, M6a backend plan Progress step 1b, SPEC §7.2 step 2a.
    tractor_clause = _chunk(
        D168, "D8.K7", "Xử phạt người điều khiển xe máy chuyên dùng"
    )
    chunks = (TRACTOR, tractor_clause, MOTORBIKE, RAILWAY, OTHER_DECREE)
    dense = Search(range(len(chunks)))
    bm25 = Search(range(len(chunks)))
    pipeline = replace(
        _pipeline(chunks, dense),
        vehicle_filter=True,
        retrieve_with=mode,
        bm25=cast(Bm25, bm25) if hybrid else None,
    )

    result = pipeline.answer(QUESTION, CURRENT)

    assert {chunk.id for chunk in result.ranked} == {
        MOTORBIKE.id,
        RAILWAY.id,
        OTHER_DECREE.id,
    }
    expected_queries = {
        "question": {QUESTION},
        "rewritten": {REWRITE},
        "both": {QUESTION, REWRITE},
    }
    assert {query for query, _ in dense.searched} == expected_queries[mode]
    assert {query for query, _ in bm25.searched} == (
        expected_queries[mode] if hybrid else set()
    )


def test_vehicle_and_period_filters_apply_before_the_candidate_limit() -> None:
    # Task card criterion 3, M6a backend plan Progress step 1b, SPEC §7.2 steps 2a–2b.
    expired_motorbike = _chunk(
        D100,
        "D6.K4.e",
        RED_LIGHT,
        valid_from=date(2020, 1, 1),
        valid_to=date(2024, 12, 31),
    )
    allowed = tuple(
        replace(MOTORBIKE, id=f"motorbike-{i}") for i in range(K_CANDIDATES)
    )
    chunks = (TRACTOR, expired_motorbike, *allowed)
    dense = Search(range(len(chunks)))
    pipeline = replace(
        _pipeline(chunks, dense),
        vehicle_filter=True,
        temporal=True,
        records=(*RECORDS, _violation(expired_motorbike, "motorbike")),
    )

    result = pipeline.answer(QUESTION, CURRENT, as_of=CURRENT)

    assert dense.searched == [(QUESTION, tuple(range(2, len(chunks))))]
    assert result.ranked == allowed


@pytest.mark.parametrize("missing", ["vehicle", "understanding", "records"])
def test_vehicle_filter_keeps_candidates_when_input_is_missing(missing: str) -> None:
    # Task card criterion 4, M6a backend plan Progress step 1b, SPEC §7.2 step 2a.
    chunks = (TRACTOR, MOTORBIKE)
    pipeline = _pipeline(chunks)
    match missing:
        case "vehicle":
            pipeline = replace(pipeline, understand_chat=_understanding(None))
        case "understanding":
            pipeline = replace(pipeline, understand_chat=None)
        case "records":
            pipeline = replace(pipeline, records=())

    result = replace(pipeline, vehicle_filter=True).answer(QUESTION, CURRENT)

    assert result.ranked == chunks


def test_vehicle_filter_keeps_chunk_if_any_article_matches_or_is_unknown() -> None:
    # Task card criterion 5, M6a backend plan Progress step 1b.
    unknown = _chunk(D168, "D9.K1", "Quy định tại Điều 9")
    mixed_match = replace(
        MOTORBIKE, provision_ids=TRACTOR.provision_ids + MOTORBIKE.provision_ids
    )
    mixed_unknown = replace(
        unknown, provision_ids=TRACTOR.provision_ids + unknown.provision_ids
    )
    pipeline = replace(
        _pipeline((TRACTOR, mixed_match, mixed_unknown)), vehicle_filter=True
    )

    result = pipeline.answer(QUESTION, CURRENT)

    assert result.ranked == (mixed_match, mixed_unknown)


def test_e9_enables_the_vehicle_filter_and_e8_leaves_it_off() -> None:
    # Task card eval criterion, M6a backend plan Progress step 1b.
    chat = FakeChat(lambda _: REFUSAL)
    embedder = FixedEmbedder()
    reranker = FixedReranker()
    corpus_ids = set(MOTORBIKE.provision_ids)
    e8 = E(
        "E8",
        chat,
        embedder,
        [MOTORBIKE],
        graph={},
        reranker=reranker,
        records=RECORDS,
        corpus_ids=corpus_ids,
    )
    assert "E9" in CONFIGS
    e9 = E(
        "E9",
        chat,
        embedder,
        [MOTORBIKE],
        graph={},
        reranker=reranker,
        records=RECORDS,
        corpus_ids=corpus_ids,
    )

    assert e8.pipeline.vehicle_filter is False
    assert e9.pipeline.vehicle_filter is True
