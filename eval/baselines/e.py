"""E1–E12: the cumulative ablation of SPEC §11.3 (plan M4 steps 3–7, M5
steps 4–5). E1 point chunks, dense only; E2 + BM25/RRF; E3 + period filter;
E4 + reference expansion; E5 + reranker; E6 + structured lookup; E7 + query
understanding, refusal and citation/number verification; E8 + candidates
retrieved with the understood rewrite (plan M6a step 1); E9 + candidates
limited to the understood vehicle's Articles (step 1b); E10 + rerank scored
against the rewrite (plan M7 step 1); E11 + an undated comparison spans
the corpus (plan M7 #8); E12 + rerank only the top 10 fused hits (CPU
latency; plan m8-rule-sanction-and-backlog A1). Prompt and chat
model as in B1. The pipeline lives in `luatgt.generation.generate`."""

from collections.abc import Collection, Mapping, Sequence
from datetime import date
from pathlib import Path

from eval.baselines import Answer
from eval.baselines.b1 import Embedder, encode_cached
from eval.schema import Sample
from luatgt.generation.generate import K_CANDIDATES, Pipeline, passage
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import ChatModel
from luatgt.retrieval.hybrid import Bm25, Dense, Tokenize, tokenize
from luatgt.retrieval.rerank import Reranker

__all__ = [
    "CONFIGS",
    "E10_RERANK_WITH",
    "K_CANDIDATES",
    "MAX_SEQ_LENGTH",
    "E",
    "passage",
]

CONFIGS = (
    "E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9", "E10", "E11", "E12"
)  # fmt: skip
E10_RERANK_WITH = "rewritten"  # the E10 variant dev picked (plan M7 step 1)
E12_REFUSE_BELOW = 0.5  # on bge's score scale (E7, plan M5 Decisions)
E12_RERANK_POOL = 10  # ~3 s of CPU rerank on 2 vCPU vs ~15 s for 30 (A1)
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
        records: Sequence[Violation] | None = None,
        lookup: str = "context",
        corpus_ids: Collection[str] | None = None,
        refuse_below: float | None = None,
        retrieve_with: str = "both",  # E8/E9 as picked on dev (plan M6a)
        rerank_with: str = E10_RERANK_WITH,
        rerank_pool: int | None = None,
    ) -> None:
        if name not in CONFIGS:
            raise ValueError(f"unknown config {name!r}")
        level = CONFIGS.index(name) + 1
        if level >= 5 and reranker is None:
            raise ValueError(f"{name} needs a reranker")
        if level >= 6 and records is None:
            raise ValueError(f"{name} needs violation records")
        if level >= 7 and corpus_ids is None:
            raise ValueError(f"{name} needs the corpus ids")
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
            records=records if level >= 6 else None,
            lookup=lookup,
            # E6 lookup (b) needs the vehicle type; E7 also refuses out of scope
            understand_chat=chat
            if level >= 7 or (level == 6 and lookup == "query")
            else None,
            corpus_ids=corpus_ids if level >= 7 else None,
            refuse_below=refuse_below if level >= 7 else None,
            earliest=min(c.valid_from for c in self.chunks) if level >= 7 else None,
            tokenize=tokenize,
            retrieve_with=retrieve_with if level >= 8 else "question",
            vehicle_filter=level >= 9,
            rerank_with=rerank_with if level >= 10 else "question",
            compare_period=level >= 11,
            rerank_pool=(rerank_pool or (E12_RERANK_POOL if level >= 12 else None))
            if level >= 5
            else None,
        )

    def answer(self, sample: Sample, current: date) -> Answer:
        out = self.pipeline.answer(sample.question, current)
        hits = tuple(passage(c) for c in out.ranked[: self.k_retrieve])
        if self.pipeline.records is None and self.pipeline.understand_chat is None:
            return Answer(out.text, hits)  # E1–E5: as in M4
        q = out.query
        info = {
            "records": len(out.records),
            "intent": q.intent if q else None,
            "vehicle_type": q.vehicle_type if q else None,
            "top_score": out.top_score,
            "refusal": out.refusal,
            "confidence": out.confidence,
            "retries": out.retries,
            "problems": list(out.problems),
        }
        return Answer(out.text, hits, info)
