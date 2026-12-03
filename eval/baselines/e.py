"""E1–E5: the cumulative retrieval ablation of SPEC §11.3 (plan M4 steps
3–7). E1 point chunks, dense only; E2 + BM25/RRF; E3 + period filter; E4 +
reference expansion; E5 + reranker. Prompt and chat model as in B1. The
pipeline itself lives in `luatgt.generation.generate` (plan M5 step 1)."""

from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

from eval.baselines import Answer
from eval.baselines.b1 import Embedder, encode_cached
from eval.schema import Sample
from luatgt.generation.generate import K_CANDIDATES, Pipeline, passage
from luatgt.ingest.index import Chunk
from luatgt.llm import ChatModel
from luatgt.retrieval.hybrid import Bm25, Dense, Tokenize, tokenize
from luatgt.retrieval.rerank import Reranker

__all__ = ["CONFIGS", "K_CANDIDATES", "MAX_SEQ_LENGTH", "E", "passage"]

CONFIGS = ("E1", "E2", "E3", "E4", "E5")
MAX_SEQ_LENGTH = 2048  # bge-m3 input; E chunks reach ~1,900 tokens (measured)


class E:
    def __init__(
        self,
        name: str,
        chat: ChatModel,
        embedder: Embedder,
        chunks: Sequence[Chunk],
        *,
        graph: Mapping[str, Sequence[tuple[str, date, date | None]]] | None = None,
        reranker: Reranker | None = None,
        cache_dir: Path | None = None,
        tokenize: Tokenize = tokenize,
        k_context: int = 5,
        k_retrieve: int = 10,
    ) -> None:
        if name not in CONFIGS:
            raise ValueError(f"unknown config {name!r}")
        level = CONFIGS.index(name) + 1
        if level >= 5 and reranker is None:
            raise ValueError(f"{name} needs a reranker")
        self.name = name
        self.chat = chat
        self.chunks = list(chunks)
        self.k_retrieve = k_retrieve
        texts = [c.text for c in self.chunks]
        self.pipeline = Pipeline(
            chat,
            self.chunks,
            Dense(encode_cached(embedder, texts, cache_dir), embedder),
            bm25=Bm25(texts, tokenize) if level >= 2 else None,
            temporal=level >= 3,
            graph=(graph or {}) if level >= 4 else None,  # no graph: no expansion
            reranker=reranker if level >= 5 else None,
            k_context=k_context,
        )

    def answer(self, sample: Sample, current: date) -> Answer:
        out = self.pipeline.answer(sample.question, current)
        hits = tuple(passage(c) for c in out.ranked[: self.k_retrieve])
        return Answer(out.text, hits)
