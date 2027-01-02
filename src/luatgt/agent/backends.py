"""Real `ToolContext` parts: behavior matching, provision search, history.

Served and offline runs share the tool code; only these callables differ
(history from Postgres or from the consolidated JSON files).
"""

import dataclasses
import json
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from typing import Any

from luatgt.agent.tools import History, Match, Search, ToolContext, violation_id
from luatgt.generation.generate import Pipeline
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.retrieval.embed import Embedder, encode_cached
from luatgt.retrieval.hybrid import Bm25, Dense, hybrid, tokenize
from luatgt.retrieval.rerank import Reranker
from luatgt.retrieval.temporal import Period

RERANK_POOL = 20  # fused candidates the reranker scores per behavior


def behavior_matcher(
    records: Sequence[Violation],
    embedder: Embedder,
    reranker: Reranker | None,
    cache_dir: Path | None = None,
    tokenize: Callable[[str], list[str]] = tokenize,
) -> Match:
    """Hybrid (BM25 + dense, RRF) over `behavior_text`, then rerank."""
    texts = [r.behavior_text for r in records]
    bm25 = Bm25(texts, tokenize)
    dense = Dense(encode_cached(embedder, texts, cache_dir), embedder)
    index = {violation_id(r): i for i, r in enumerate(records)}

    def match(
        text: str, pool: Sequence[Violation], limit: int
    ) -> list[tuple[Violation, float]]:
        allowed = [i for r in pool if (i := index.get(violation_id(r))) is not None]
        if not allowed:
            return []
        fused = hybrid(text, bm25, dense, max(RERANK_POOL, limit), allowed)
        found = [records[i] for i in fused]
        if reranker is None:  # fused rank as a score: 1, 1/2, 1/3, ...
            return [(r, 1 / (n + 1)) for n, r in enumerate(found[:limit])]
        scores = reranker.score(text, [r.behavior_text for r in found])
        order = sorted(range(len(found)), key=lambda i: -scores[i])
        return [(found[i], scores[i]) for i in order[:limit]]

    return match


def pipeline_search(pipeline: Pipeline) -> Search:
    """`search_provisions` over the fast path's chunks and filters."""

    def search(
        query: str, period: Period, vehicle: str | None, limit: int
    ) -> list[tuple[Chunk, float]]:
        return pipeline.rank(query, period, vehicle, limit)

    return search


def offline_history(folder: Path = Path("data/processed/consolidated")) -> History:
    """`PgStore.history` read from the consolidated JSON files."""
    if not folder.is_dir():  # an empty history would turn every ref not_found
        raise FileNotFoundError(f"{folder}: no consolidated corpus")
    versions: dict[str, list[dict[str, Any]]] = {}
    for path in sorted(folder.glob("*.json")):
        for v in json.loads(path.read_text(encoding="utf-8"))["versions"]:
            versions.setdefault(v["provision_id"], []).append(
                {
                    "provision_id": v["provision_id"],
                    "content": v.get("content"),
                    "valid_from": v["valid_from"],
                    "valid_to": v.get("valid_to"),
                    "amended_by": v.get("amended_by"),
                }
            )
    for rows in versions.values():
        rows.sort(key=lambda v: v["valid_from"])

    def history(provision_id: str) -> list[dict[str, Any]] | None:
        return versions.get(provision_id)

    return history


MATCH_CACHE = Path("data/processed/e")  # cached record vectors, when present


def pipeline_context(
    pipeline: Pipeline, history: History, today: date | None = None
) -> ToolContext:
    """A `ToolContext` over a loaded pipeline: its records, corpus ids, embedder
    and the agent's reranker; `history` gives provision versions."""
    pipeline = pipeline.for_agent
    records = list(pipeline.records or [])
    if not records or pipeline.earliest is None:
        raise ValueError("the pipeline has no violation records or corpus dates")
    cache = MATCH_CACHE if MATCH_CACHE.is_dir() else None
    return ToolContext(
        records=records,
        history=history,
        earliest=pipeline.earliest,
        current=today or date.today(),
        match=behavior_matcher(
            records, pipeline.dense.embedder, pipeline.reranker, cache
        ),
        search=pipeline_search(pipeline),
        corpus_ids=frozenset(pipeline.corpus_ids or ()),
    )


def served_context(pipeline: Pipeline, reader: Any) -> ToolContext:
    """`/mcp`'s context: history and dense search read through `reader`, the
    read-only pool (SPEC §17.5); the rest is the API's loaded pipeline."""
    from luatgt.db.store import PgDense, PgStore

    if isinstance(pipeline.dense, PgDense):
        dense = PgDense(reader, pipeline.dense.embedder, pipeline.dense.chunks)
        pipeline = dataclasses.replace(pipeline, dense=dense)
    return pipeline_context(pipeline, PgStore(reader).history)
