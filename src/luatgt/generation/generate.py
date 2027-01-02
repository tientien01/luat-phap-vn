"""The answer pipeline of SPEC §7.2, shared by eval configs and the API:
[query understanding →] period filter → dense or hybrid retrieval → rerank
→ expansion [→ structured lookup] → prompt → chat [→ verify, retry once].
Brackets are the M5 steps (E6, E7), off unless configured."""

import time
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from functools import cached_property

from luatgt.generation import Passage
from luatgt.generation.accident import (
    graver_records,
    mentions_accident,
    with_criminal_note,
)
from luatgt.generation.citations import REFUSAL
from luatgt.generation.favorable import (
    NOTE,
    cited_records,
    lighter_today,
    prepare,
    same_act,
)
from luatgt.generation.prompts import messages
from luatgt.generation.verify import retry_messages, says_refusal, verify
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import ChatModel
from luatgt.retrieval.expand import expand
from luatgt.retrieval.hybrid import Bm25, Dense, Tokenize, hybrid, rrf, tokenize
from luatgt.retrieval.query_understanding import Query, understand
from luatgt.retrieval.rerank import Reranker, rerank_scored
from luatgt.retrieval.temporal import Period, has_date, overlaps, question_period

K_CANDIDATES = 30  # fused hits per query (§7.2 step 2b)
K_RECORDS = 5  # records the query lookup (E6 variant b) adds
# the same act in two vehicles' Articles overlaps 0.71 or more; other acts reach
# 0.70, so the match must also be the best one the other way round
SAME_ACT = 0.71
ALL_VEHICLES = ("car", "motorbike", "tractor", "bicycle")  # US-01 AC2
MAX_ADDED = 4  # chunks `_complete` adds to the context
RETRIEVE_WITH = ("question", "rewritten", "both")
RERANK_WITH = ("question", "rewritten", "max")


def passage(c: Chunk) -> Passage:
    return Passage(c.text, c.document_id, c.provision_ids, c.valid_from, c.valid_to)


def record_passage(r: Violation) -> Passage:
    return Passage(
        r.behavior_text, r.document_id, (r.provision_id,), r.valid_from, r.valid_to
    )


@dataclass(frozen=True)
class Generated:
    text: str
    ranked: tuple[Chunk, ...]  # every candidate, best first
    context: tuple[Chunk, ...]  # what the prompt held, expansions included
    records: tuple[Violation, ...] = ()
    period: Period | None = None
    query: Query | None = None
    top_score: float | None = None  # best rerank score
    refusal: str | None = None  # out_of_scope | out_of_range | low_score
    confidence: str = "high"  # "low" when verification still fails after a retry
    problems: tuple[str, ...] = ()  # verification problems of the final answer
    retries: int = 0
    timings: dict[str, float] = field(default_factory=dict)  # stage -> seconds


@dataclass
class Pipeline:
    """One retrieval-and-answer configuration. `bm25` None → dense only;
    `temporal` False → no period filter; `graph` None → no expansion;
    `reranker` None → no rerank; `records` None → no structured lookup;
    `understand_chat` None → no query understanding; `corpus_ids` None → no
    verification. `retrieve_with` picks the candidate query: the question,
    the understood rewrite, or both fused; `rerank_with` the rerank query:
    the question, the rewrite, or the higher of both scores per candidate.
    `vehicle_filter` drops candidates from Articles of another vehicle than
    the understood one (SPEC §7.2 2a; vehicles from the records)."""

    chat: ChatModel
    chunks: Sequence[Chunk]
    dense: Dense
    bm25: Bm25 | None = None
    temporal: bool = False
    graph: Mapping[str, Sequence[tuple[str, date, date | None]]] | None = None
    reranker: Reranker | None = None
    k_context: int = 5
    records: Sequence[Violation] | None = None
    lookup: str = "context"  # E6 variant: "context" (a) | "query" (b)
    understand_chat: ChatModel | None = None
    corpus_ids: Collection[str] | None = None
    refuse_below: float | None = None  # top rerank score threshold (§7.3)
    earliest: date | None = None  # first corpus date (§7.3, US-02 AC4)
    tokenize: Tokenize = tokenize
    retrieve_with: str = "question"
    vehicle_filter: bool = False
    rerank_with: str = "question"
    compare_period: bool = False  # E11: undated comparison spans the corpus
    rerank_pool: int | None = None  # rerank only the top N fused hits (CPU cost)
    # the agent's and /mcp's reranker when it is not `reranker`, with the refusal
    # threshold of its own score scale (decision 0007); read through `for_agent`
    agent_reranker: Reranker | None = None
    agent_refuse_below: float | None = None
    _record_index: Bm25 | None = field(default=None, init=False, repr=False)
    _article_vehicle: dict[str, str] | None = field(
        default=None, init=False, repr=False
    )

    def __post_init__(self) -> None:
        if self.retrieve_with not in RETRIEVE_WITH:
            raise ValueError(f"retrieve_with must be one of {RETRIEVE_WITH}")
        if self.rerank_with not in RERANK_WITH:
            raise ValueError(f"rerank_with must be one of {RERANK_WITH}")
        if self.rerank_pool is not None and self.rerank_pool < self.k_context:
            # a smaller pool would fill the context with unscored chunks
            raise ValueError(f"rerank_pool must be >= k_context ({self.k_context})")
        if self.records:
            prepare(self.records)  # A9 note: tokenize at build, not per request

    @cached_property
    def for_agent(self) -> "Pipeline":
        """This pipeline with the agent's reranker, for its tools and for every
        question routed to it that the fast path answers instead. Built once:
        the record index is not made again per request."""
        if self.agent_reranker is None:
            return self
        return replace(
            self,
            reranker=self.agent_reranker,
            refuse_below=self.agent_refuse_below,
            agent_reranker=None,
            agent_refuse_below=None,
        )

    def _vehicle_ok(self, vehicle: str | None) -> Callable[[Chunk], bool]:
        """Chunk test: an Article of the chunk is `vehicle`'s or names none."""
        if not (self.vehicle_filter and vehicle and self.records):
            return lambda c: True
        if self._article_vehicle is None:
            named: dict[str, set[str | None]] = {}
            for r in self.records:
                named.setdefault(r.provision_id.split(".")[0], set()).add(
                    r.vehicle_type
                )
            # an Article on several vehicles (Decree 168/2024 Art. 18) is no one's
            self._article_vehicle = {
                a: v
                for a, vs in named.items()
                if len(vs) == 1 and (v := next(iter(vs))) is not None
            }
        known = self._article_vehicle
        return lambda c: any(
            known.get(pid.split(".")[0], vehicle) == vehicle for pid in c.provision_ids
        )

    def _candidates(self, text: str, allowed: list[int] | None) -> list[int]:
        if self.bm25:
            return hybrid(text, self.bm25, self.dense, K_CANDIDATES, allowed)
        return self.dense.search(text, K_CANDIDATES, allowed)

    def rank(
        self, text: str, period: Period, vehicle: str | None, limit: int
    ) -> list[tuple[Chunk, float]]:
        """Chunks valid in `period` (and of `vehicle`'s Articles when the
        vehicle filter is on), fused then reranked: the agent's
        `search_provisions` (SPEC §17.3). `answer` keeps its own inline
        ranking. Without a reranker the score is 1 / fused rank."""
        vehicle_ok = self._vehicle_ok(vehicle)
        allowed = [
            i
            for i, c in enumerate(self.chunks)
            if overlaps(c.valid_from, c.valid_to, period) and vehicle_ok(c)
        ]
        ranked = [self.chunks[i] for i in self._candidates(text, allowed)]
        if self.reranker is None:
            return [(c, 1 / (n + 1)) for n, c in enumerate(ranked[:limit])]
        size = max(self.rerank_pool, limit) if self.rerank_pool else len(ranked)
        return rerank_scored(text, ranked[:size], self.reranker, limit)

    def _complete(
        self,
        context: Sequence[Chunk],
        question: str,
        period: Period | None,
        query: Query | None,
    ) -> list[Chunk]:
        """Chunks the ranking misses because their wording or vehicle differs:
        the same act for the other vehicle types when the question names none
        (US-01 AC2), and the graver Clause that replaces an act that caused an
        accident. Read from the records: no model call."""
        if not self.records or period is None:
            return []
        valid = [r for r in self.records if overlaps(r.valid_from, r.valid_to, period)]
        held = {pid for c in context for pid in c.provision_ids}
        found = [r for r in valid if r.provision_id in held]
        found.sort(  # best-ranked chunk first
            key=lambda r: next(
                i for i, c in enumerate(context) if r.provision_id in c.provision_ids
            )
        )
        more: list[Violation] = []
        if query is not None and query.vehicle_type is None:
            for vehicle in ALL_VEHICLES:
                pool = [r for r in valid if r.vehicle_type == vehicle]
                for r in found:
                    if r.vehicle_type in (None, vehicle):
                        continue
                    own = [o for o in valid if o.vehicle_type == r.vehicle_type]
                    same = same_act(r, pool, SAME_ACT)
                    if same is not None and same_act(same, own, SAME_ACT) == r:
                        more.append(same)
                        break  # one act per vehicle: the best-ranked one
        if mentions_accident(question):
            # only the best match and its siblings: a Clause linked from a
            # lower hit fined a drunk rider's own fall as another act's accident
            acts = [*found[:1], *more]
            more = [g for r in acts for g in graver_records(r, valid)] + more
        wanted = list(
            dict.fromkeys(r.provision_id for r in more if r.provision_id not in held)
        )[:MAX_ADDED]
        return [
            c
            for pid in wanted
            for c in self.chunks
            if pid in c.provision_ids and overlaps(c.valid_from, c.valid_to, period)
        ]

    def _lookup(
        self, context: Sequence[Chunk], period: Period | None, query: Query | None
    ) -> list[Violation]:
        if not self.records:
            return []

        def valid(r: Violation) -> bool:
            return period is None or overlaps(r.valid_from, r.valid_to, period)

        if self.lookup == "context":
            ids = {pid for c in context for pid in c.provision_ids}
            return [r for r in self.records if r.provision_id in ids and valid(r)]
        if query is None:
            raise ValueError("lookup 'query' needs query understanding")
        if self._record_index is None:
            texts = [r.behavior_text for r in self.records]
            self._record_index = Bm25(texts, self.tokenize)
        allowed = [
            i
            for i, r in enumerate(self.records)
            if valid(r)
            and (
                query.vehicle_type is None
                or r.vehicle_type in (query.vehicle_type, None)
            )
        ]
        idx = self._record_index.search(query.rewritten_query, K_RECORDS, allowed)
        return [self.records[i] for i in idx]

    def _write(
        self, prompt: list[dict[str, str]], on_token: Callable[[str], None] | None
    ) -> str:
        stream = getattr(self.chat, "stream", None)
        if on_token is None or stream is None:
            return self.chat.chat(prompt)
        parts = []
        for piece in stream(prompt):
            on_token(piece)
            parts.append(piece)
        return "".join(parts)

    def period(
        self, question: str, current: date, as_of: date | None, intent: str | None
    ) -> Period | None:
        """The period retrieval and lookup use; `intent` from understanding."""
        if as_of is not None:
            return (as_of, as_of)
        period = question_period(question, current) if self.temporal else None
        if (
            self.compare_period
            and period is not None
            and self.earliest is not None
            and intent == "compare_over_time"
            and not has_date(question)
        ):  # "hiện nay và trước đây": every version since the corpus starts (US-03)
            period = (self.earliest, current)
        return period

    def prompt(
        self,
        question: str,
        current: date,
        ranked: Sequence[Chunk],
        period: Period | None,
        query: Query | None,
        as_of: date | None = None,
        applied_date: bool = True,
    ) -> tuple[list[Chunk], list[Violation], list[dict[str, str]]]:
        """(context, records, prompt) for the ranked candidates; the eval
        judge rebuilds a run's prompt with it (plan A3). `applied_date` False:
        no "Thời điểm áp dụng" line, as prompt answer-v1 had."""
        context = list(ranked[: self.k_context])
        context += self._complete(context, question, period, query)
        if self.graph is not None and period is not None:
            context += expand(context, self.chunks, self.graph, period)
        records = self._lookup(context, period, query)
        passages = [passage(c) for c in context]
        # a rule expired today read as "no basis" for a past day (plan m8 A2)
        past_day = (
            applied_date
            and period
            and as_of is None
            and period[0] == period[1] < current
        )
        on = period[0] if period and past_day else None
        return (
            context,
            records,
            messages(question, current, passages, records, as_of, on),
        )

    def answer(
        self,
        question: str,
        current: date,
        as_of: date | None = None,
        on_token: Callable[[str], None] | None = None,
        on_retry: Callable[[], None] | None = None,
        query: Query | None = None,
    ) -> Generated:
        """`as_of` (the API's date picker) overrides a date in the question.
        `on_token` streams the answer as written (SSE); `on_retry` says a
        failed verification is about to rewrite it. `query`: understanding
        already done (the API's router), so it is not asked again."""
        timings: dict[str, float] = {}
        mark = time.perf_counter()

        def lap(stage: str) -> None:  # time since the last lap, summed per stage
            nonlocal mark
            now = time.perf_counter()
            timings[stage] = round(timings.get(stage, 0.0) + now - mark, 3)
            mark = now

        if query is None and self.understand_chat:
            query = understand(self.understand_chat, question)
            lap("understand")
        period = self.period(question, current, as_of, query.intent if query else None)
        if query is not None and query.intent == "out_of_scope":
            return Generated(
                REFUSAL, (), (), period=period, query=query, refusal="out_of_scope",
                timings=timings,
            )  # fmt: skip
        if (
            self.earliest is not None
            and period is not None
            and (period[0] > current or period[1] < self.earliest)
        ):
            return Generated(
                REFUSAL, (), (), period=period, query=query, refusal="out_of_range",
                timings=timings,
            )  # fmt: skip
        vehicle_ok = self._vehicle_ok(query.vehicle_type if query else None)
        allowed = (
            None
            if period is None and not (self.vehicle_filter and query)
            else [
                i
                for i, c in enumerate(self.chunks)
                if (period is None or overlaps(c.valid_from, c.valid_to, period))
                and vehicle_ok(c)
            ]
        )
        rewrite = query.rewritten_query if query is not None else question
        if self.retrieve_with == "question" or rewrite == question:
            idx = self._candidates(question, allowed)
        elif self.retrieve_with == "rewritten":
            idx = self._candidates(rewrite, allowed)
        else:
            both = [self._candidates(t, allowed) for t in (question, rewrite)]
            idx = rrf(both)[:K_CANDIDATES]
        ranked = [self.chunks[i] for i in idx]
        lap("retrieve")
        top: float | None = None
        if self.reranker is not None:
            tail = ranked[self.rerank_pool :] if self.rerank_pool else []
            ranked = ranked[: self.rerank_pool] if self.rerank_pool else ranked
            # colloquial wording ranks the right clause low (plan M7 step 1)
            if self.rerank_with == "question" or rewrite == question:
                scored = rerank_scored(question, ranked, self.reranker, len(ranked))
            elif self.rerank_with == "rewritten":
                scored = rerank_scored(rewrite, ranked, self.reranker, len(ranked))
            else:
                texts = [c.text for c in ranked]
                pairs = zip(
                    self.reranker.score(question, texts),
                    self.reranker.score(rewrite, texts),
                    strict=True,
                )
                best = [max(q, r) for q, r in pairs]
                order = sorted(range(len(ranked)), key=lambda i: -best[i])
                scored = [(ranked[i], best[i]) for i in order]
            ranked = [c for c, _ in scored] + tail  # tail keeps its fused order
            top = scored[0][1] if scored else None
            lap("rerank")
        # no candidate left (filters) → refuse rather than answer from nothing
        if not ranked or (
            self.refuse_below is not None and (top is None or top < self.refuse_below)
        ):
            return Generated(
                REFUSAL, tuple(ranked), (), period=period, query=query,
                top_score=top, refusal="low_score", timings=timings,
            )  # fmt: skip
        context, records, prompt = self.prompt(
            question, current, ranked, period, query, as_of
        )
        passages = [passage(c) for c in context]
        text = self._write(prompt, on_token)
        lap("generate")
        problems: tuple[str, ...] = ()
        retries = 0
        if self.corpus_ids is not None:
            evidence = passages + [record_passage(r) for r in records]
            check = verify(text, evidence, self.corpus_ids, records, question)
            lap("verify")
            if not check.ok:
                retries = 1
                if on_retry is not None:
                    on_retry()
                text = self._write(retry_messages(prompt, text, check), on_token)
                lap("retry")
                check = verify(text, evidence, self.corpus_ids, records, question)
                lap("verify")
            problems = check.problems
        if (
            period is not None
            and period[1] < current
            and self.records
            and not says_refusal(text)
            and lighter_today(cited_records(text, records), self.records, current)
        ):  # §4.4: a past day's rule heavier than today's (plan m8 A9)
            text += "\n\n" + NOTE
        if not says_refusal(text):
            text = with_criminal_note(text, question)
        return Generated(
            text,
            tuple(ranked),
            tuple(context),
            tuple(records),
            period,
            query,
            top,
            None,
            "low" if problems else "high",
            problems,
            retries,
            timings,
        )
