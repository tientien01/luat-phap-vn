"""The answer pipeline of SPEC §7.2 (steps 2b–5), shared by eval configs and the
API: period filter → dense or hybrid retrieval → rerank → expansion → prompt
→ chat."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from luatgt.generation import Passage
from luatgt.generation.prompts import messages
from luatgt.ingest.index import Chunk
from luatgt.llm import ChatModel
from luatgt.retrieval.expand import expand
from luatgt.retrieval.hybrid import Bm25, Dense, hybrid
from luatgt.retrieval.rerank import Reranker, rerank
from luatgt.retrieval.temporal import overlaps, question_period

K_CANDIDATES = 30  # fused hits per query (§7.2 step 2b)


def passage(c: Chunk) -> Passage:
    return Passage(c.text, c.document_id, c.provision_ids, c.valid_from, c.valid_to)


@dataclass(frozen=True)
class Generated:
    text: str
    ranked: tuple[Chunk, ...]  # every candidate, best first
    context: tuple[Chunk, ...]  # what the prompt held, expansions included


@dataclass
class Pipeline:
    """One retrieval-and-answer configuration. `bm25` None → dense only;
    `temporal` False → no period filter; `graph` None → no expansion;
    `reranker` None → no rerank."""

    chat: ChatModel
    chunks: Sequence[Chunk]
    dense: Dense
    bm25: Bm25 | None = None
    temporal: bool = False
    graph: Mapping[str, Sequence[tuple[str, date, date | None]]] | None = None
    reranker: Reranker | None = None
    k_context: int = 5

    def answer(self, question: str, current: date) -> Generated:
        period = question_period(question, current) if self.temporal else None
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
            hybrid(question, self.bm25, self.dense, K_CANDIDATES, allowed)
            if self.bm25
            else self.dense.search(question, K_CANDIDATES, allowed)
        )
        ranked = [self.chunks[i] for i in idx]
        if self.reranker is not None:
            ranked = rerank(question, ranked, self.reranker, len(ranked))
        context = ranked[: self.k_context]
        if self.graph is not None and period is not None:
            context += expand(context, self.chunks, self.graph, period)
        prompt = messages(question, current, [passage(c) for c in context])
        return Generated(self.chat.chat(prompt), tuple(ranked), tuple(context))
