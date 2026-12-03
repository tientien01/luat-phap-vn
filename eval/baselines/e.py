"""E1–E5: the cumulative retrieval ablation of SPEC §11.3 (plan M4 steps
3–7). E1 point chunks, dense only; E2 + BM25/RRF; E3 + period filter; E4 +
reference expansion; E5 + reranker. Prompt and chat model as in B1."""

from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

from eval.baselines import Answer, Passage
from eval.baselines.b1 import Embedder, encode_cached
from eval.baselines.prompt import messages
from eval.schema import Sample
from luatgt.ingest.index import Chunk
from luatgt.llm import ChatModel
from luatgt.retrieval.expand import expand
from luatgt.retrieval.hybrid import Bm25, Dense, Tokenize, hybrid, tokenize
from luatgt.retrieval.rerank import Reranker, rerank
from luatgt.retrieval.temporal import overlaps, question_period

CONFIGS = ("E1", "E2", "E3", "E4", "E5")
K_CANDIDATES = 30  # fused hits per query (§7.2 step 2b)
MAX_SEQ_LENGTH = 2048  # bge-m3 input; E chunks reach ~1,900 tokens (measured)


def passage(c: Chunk) -> Passage:
    return Passage(c.text, c.document_id, c.provision_ids, c.valid_from, c.valid_to)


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
        self.temporal = level >= 3
        self.graph = (graph or {}) if level >= 4 else None  # no graph: no expansion
        self.reranker = reranker if level >= 5 else None
        self.k_context = k_context
        self.k_retrieve = k_retrieve
        texts = [c.text for c in self.chunks]
        self.dense = Dense(encode_cached(embedder, texts, cache_dir), embedder)
        self.bm25 = Bm25(texts, tokenize) if level >= 2 else None

    def answer(self, sample: Sample, current: date) -> Answer:
        q = sample.question
        period = question_period(q, current) if self.temporal else None
        allowed = (
            None
            if period is None
            else [
                i
                for i, c in enumerate(self.chunks)
                if overlaps(c.valid_from, c.valid_to, period)
            ]
        )
        idx = (
            hybrid(q, self.bm25, self.dense, K_CANDIDATES, allowed)
            if self.bm25
            else self.dense.search(q, K_CANDIDATES, allowed)
        )
        ranked = [self.chunks[i] for i in idx]
        if self.reranker is not None:
            ranked = rerank(q, ranked, self.reranker, len(ranked))
        context = ranked[: self.k_context]
        if self.graph is not None and period is not None:
            context += expand(context, self.chunks, self.graph, period)
        prompt = messages(q, current, [passage(c) for c in context])
        hits = tuple(passage(c) for c in ranked[: self.k_retrieve])
        return Answer(self.chat.chat(prompt), hits)
