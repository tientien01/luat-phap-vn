"""FastAPI app (SPEC §9): `POST /api/ask` runs the E11 pipeline (SSE with
`stream: true`), provision history, violations lookup, feedback, health.
Per-IP rate limit, CORS and Langfuse tracing from the environment (M6a).

Run: uv run --group embed --env-file .env uvicorn luatgt.api.main:app
Environment: AZURE_OPENAI_* as in eval (AZURE_OPENAI_ANSWER_DEPLOYMENT)."""

import asyncio
import json
import logging
import math
import os
import re
import threading
import time
import uuid
import weakref
from collections import deque
from collections.abc import AsyncIterator, Callable, Collection, Mapping, Sequence
from contextlib import AsyncExitStack, asynccontextmanager
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any, Protocol

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, field_validator

from luatgt.agent.tools import ToolContext
from luatgt.api.tracing import Tracer, make_tracer
from luatgt.generation.citations import parse_citations
from luatgt.generation.generate import Generated, Pipeline
from luatgt.generation.prompts import cite
from luatgt.generation.verify import raw_ids
from luatgt.ingest.extract import VEHICLE_TYPES, Violation
from luatgt.ingest.index import doc_label
from luatgt.llm import ChatModel

log = logging.getLogger("luatgt.api")

_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
REFUSE_BELOW = 0.5  # E7 threshold picked on dev (plan M5 Decisions)
MESSAGES = {
    "out_of_scope": (
        "Câu hỏi nằm ngoài phạm vi hỗ trợ. Hệ thống chỉ trả lời về xử phạt vi phạm "
        "hành chính và quy tắc giao thông đường bộ Việt Nam."
    ),
    "out_of_range": "Ngày được hỏi nằm ngoài phạm vi dữ liệu của hệ thống.",
    None: "Không tìm thấy quy định phù hợp để trả lời câu hỏi này.",
}


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)
    as_of: date | None = None
    stream: bool = False

    @field_validator("as_of", mode="before")
    @classmethod
    def _iso_date(cls, v: object) -> object:
        # pydantic also takes epoch numbers and datetimes; §9 says a date
        if v is not None and not (isinstance(v, str) and _ISO_DATE.fullmatch(v)):
            raise ValueError("as_of must be a YYYY-MM-DD string or null")
        return v

    @field_validator("stream", mode="before")
    @classmethod
    def _bool(cls, v: object) -> object:
        if not isinstance(v, bool):  # no "off", 0, "false"
            raise ValueError("stream must be a boolean")  # noqa: TRY004 (pydantic wants ValueError)
        return v

    @field_validator("question")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question is blank")
        return v.strip()


class Citation(BaseModel):
    provision_id: str
    document_title: str
    path: str
    content: str
    valid_from: date | None
    valid_to: date | None


class AskResponse(BaseModel):
    answer: str
    as_of_used: date
    as_of_until: date | None = None  # last day when the period spans several
    intent: str | None
    citations: list[Citation]
    structured: list[dict[str, Any]] | None
    confidence: str
    trace_id: str


def _related(a: str, b: str) -> bool:
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


def citations(gen: Generated, known: Collection[str] | None = None) -> list[Citation]:
    """Each id the answer cites, with the context text that backs it; an id
    outside `known` (the corpus) gets no card, not its parent's text."""
    out: list[Citation] = []
    for pid in dict.fromkeys(parse_citations(gen.text) + raw_ids(gen.text)):
        if known is not None and pid not in known:
            continue
        chunk = next(
            (c for c in gen.context if any(_related(pid, p) for p in c.provision_ids)),
            None,
        )
        if chunk is not None:
            out.append(
                Citation(
                    provision_id=pid,
                    document_title=doc_label(chunk.document_id),
                    path=cite(pid),
                    content=chunk.text,
                    valid_from=chunk.valid_from,
                    valid_to=chunk.valid_to,
                )
            )
            continue
        record = next((r for r in gen.records if _related(pid, r.provision_id)), None)
        if record is not None:
            out.append(
                Citation(
                    provision_id=pid,
                    document_title=doc_label(record.document_id),
                    path=cite(pid),
                    content=record.behavior_text,
                    valid_from=record.valid_from,
                    valid_to=record.valid_to,
                )
            )
    return out


def respond(
    gen: Generated, today: date, trace_id: str, known: Collection[str] | None = None
) -> AskResponse:
    as_of = gen.period[0] if gen.period else today
    until = gen.period[1] if gen.period and gen.period[1] != gen.period[0] else None
    refused = gen.refusal is not None or gen.text.strip().upper().startswith(
        "KHÔNG TÌM THẤY QUY ĐỊNH"
    )
    return AskResponse(
        answer=MESSAGES.get(gen.refusal, MESSAGES[None]) if refused else gen.text,
        as_of_used=as_of,
        as_of_until=until,
        intent=gen.query.intent if gen.query else None,
        citations=[] if refused else citations(gen, known),  # US-05 AC3
        structured=(
            None if refused or not gen.records else [asdict(r) for r in gen.records]
        ),
        confidence="low" if refused or gen.confidence == "low" else "high",
        trace_id=trace_id,
    )


def trace_details(gen: Generated, latency_s: float) -> dict[str, Any]:
    """Trace metadata and tags: the evidence behind an answer, for debugging
    live asks in Langfuse (why it refused, what it read, which stage was slow)."""
    tags = []
    if gen.refusal is not None:
        tags.append(f"refusal:{gen.refusal}")
    elif gen.text.strip().upper().startswith("KHÔNG TÌM THẤY QUY ĐỊNH"):
        tags.append("refusal:model")  # the model found no basis in its context
    if gen.confidence == "low":
        tags.append("confidence:low")
    if gen.retries:
        tags.append("retried")
    q = gen.query
    return {
        "period": [d.isoformat() for d in gen.period] if gen.period else None,
        "intent": q.intent if q else None,
        "vehicle_type": q.vehicle_type if q else None,
        "rewritten_query": q.rewritten_query if q else None,
        "top_score": gen.top_score,
        "refusal": gen.refusal,
        "confidence": gen.confidence,
        "retries": gen.retries,
        "problems": list(gen.problems),
        "context_ids": [c.id for c in gen.context],
        "ranked_ids": [c.id for c in gen.ranked[:10]],
        "timings": dict(gen.timings),
        "latency_s": round(latency_s, 3),
        "tags": tags,
    }


def _require(records: Sequence[Violation]) -> None:
    if not records:  # E9's vehicle filter and the lookup would silently turn off
        raise RuntimeError("no violation records; run luatgt.ingest.extract / db.load")


def _configure(conn: Any) -> None:
    conn.autocommit = True  # reads only; no idle-in-transaction sessions
    conn.execute("SET statement_timeout = '15s'")  # a locked table fails, not hangs


def build_pipeline(chat: ChatModel | None = None) -> Pipeline:
    """The E11 configuration over the local corpus, with the ONNX int8 models
    (`models/export_onnx.py`; user choice, plan M6a step 2): no torch. `chat`
    replaces the Azure model (the stdio MCP server needs no LLM)."""
    deployment = os.environ.get("AZURE_OPENAI_ANSWER_DEPLOYMENT", "")
    if chat is None and not deployment:  # checked before minutes of model loading
        raise RuntimeError("AZURE_OPENAI_ANSWER_DEPLOYMENT is not set")
    from luatgt.ingest.extract import load_violations
    from luatgt.ingest.index import load_chunks
    from luatgt.llm import AzureChat
    from luatgt.retrieval import embed
    from luatgt.retrieval.embed import OnnxEmbedder, encode_cached
    from luatgt.retrieval.expand import load_graph
    from luatgt.retrieval.hybrid import Bm25, Dense
    from luatgt.retrieval.rerank import OnnxReranker

    chat = chat or AzureChat(deployment)
    embedder = OnnxEmbedder(embed.SERVING_DIR, embed.SERVING_MAX)
    url = os.environ.get("DATABASE_URL")
    if url:  # Postgres + pgvector (plan M6a step 3)
        from psycopg_pool import ConnectionPool

        from luatgt.db import store

        pool = ConnectionPool(  # check: Azure drops idle connections
            url,
            min_size=1,
            max_size=8,  # > max_concurrent_asks: other routes keep a connection
            kwargs={"connect_timeout": 10},  # a dead host fails instead of hanging
            configure=_configure,
            check=ConnectionPool.check_connection,
            open=True,
        )
        try:
            with pool.connection() as conn:
                store.check_embedder(conn, embedder.name)
                chunks = store.read_chunks(conn)
                ids = store.read_corpus_ids(conn)
                graph = store.read_graph(conn)
                records = store.read_violations(conn)
            _require(records)
        except Exception:
            pool.close()
            raise
        dense: Dense = store.PgDense(pool, embedder, chunks)
    else:  # the processed files, as eval reads them
        corpus = Path(os.environ.get("LUATGT_CORPUS", "data/processed/consolidated"))
        chunks = load_chunks(embedder.count_tokens, corpus)
        ids = {
            p["id"]
            for f in sorted(corpus.glob("*.json"))
            for p in json.loads(f.read_text(encoding="utf-8"))["provisions"]
        }
        graph = load_graph(corpus)
        records = load_violations()
        _require(records)
        vectors = encode_cached(
            embedder, [c.text for c in chunks], Path("data/processed/e")
        )
        dense = Dense(vectors, embedder)
    texts = [c.text for c in chunks]
    return Pipeline(
        chat,
        chunks,
        dense,
        bm25=Bm25(texts),
        temporal=True,
        graph=graph,
        reranker=OnnxReranker(Path("models/onnx/bge-reranker-v2-m3/int8")),
        records=records,
        understand_chat=chat,
        corpus_ids=ids,
        refuse_below=REFUSE_BELOW,
        earliest=min(c.valid_from for c in chunks),
        retrieve_with="both",  # E8 variant picked on dev (plan M6a step 1)
        vehicle_filter=True,  # E9 (plan M6a step 1b)
        rerank_with="rewritten",  # E10 (plan M7 step 1)
        compare_period=True,  # E11 (plan M7 #8)
        rerank_pool=10,  # E12 (plan m8-rule-sanction-and-backlog A1)
    )


class FeedbackRequest(BaseModel):
    trace_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    rating: int
    comment: str | None = Field(default=None, max_length=2000)

    @field_validator("comment")
    @classmethod
    def _text(cls, v: str | None) -> str | None:
        if v is not None and "\0" in v:  # Postgres text cannot hold NUL
            raise ValueError("comment contains a NUL character")
        return v

    @field_validator("rating", mode="before")
    @classmethod
    def _thumb(cls, v: object) -> object:
        if isinstance(v, bool) or v not in (-1, 1):
            raise ValueError("rating must be -1 or 1")
        return v


class Store(Protocol):
    def history(self, provision_id: str) -> list[dict[str, Any]] | None: ...

    def violations(
        self, vehicle_type: str | None, tag: str | None, as_of: date, limit: int
    ) -> list[Violation]: ...

    def add_feedback(self, trace_id: str, rating: int, comment: str | None) -> None: ...

    def take_ask(self, day: date, cap: int) -> bool: ...


EPOCH = date(1970, 1, 1).toordinal()  # day numbers of the UTC clock


@dataclass(frozen=True)
class Settings:
    rate_per_minute: int = 10  # user decision 2026-12-05 (SPEC §8.4 budget)
    rate_per_day: int = 20  # user decision 2026-12-08 (plan m8-...-backlog A4)
    cors_origins: tuple[str, ...] = ()  # the SPA's domain only (§8.2)
    trusted_proxy: bool = False  # behind Azure ingress: client IP from X-Forwarded-For
    max_concurrent_asks: int = 4  # asks running at once; more get 503 (CPU, LLM budget)
    ask_per_day_total: int = 100  # all clients together (A4; ~$0.6/day worst case)
    mcp_rate_per_minute: int = 30  # per IP on /mcp (SPEC §17.5)
    mcp_allowed_hosts: tuple[str, ...] = ()  # Host allowlist; empty: localhost

    @classmethod
    def from_env(cls, env: Mapping[str, str] = os.environ) -> "Settings":
        origins = env.get("LUATGT_CORS_ORIGINS", "")
        if "*" in origins:  # §8.2: the SPA's domain only
            raise ValueError("LUATGT_CORS_ORIGINS must list origins, not '*'")
        settings = cls(
            int(env.get("LUATGT_RATE_PER_MINUTE", cls.rate_per_minute)),
            int(env.get("LUATGT_RATE_PER_DAY", cls.rate_per_day)),
            tuple(
                o.strip()
                for o in env.get("LUATGT_CORS_ORIGINS", "").split(",")
                if o.strip()
            ),
            env.get("LUATGT_TRUSTED_PROXY", "") == "1",
            int(env.get("LUATGT_MAX_CONCURRENT_ASKS", cls.max_concurrent_asks)),
            int(env.get("LUATGT_ASK_PER_DAY_TOTAL", cls.ask_per_day_total)),
            int(env.get("LUATGT_MCP_RATE_PER_MINUTE", cls.mcp_rate_per_minute)),
            tuple(
                h.strip()
                for h in env.get("LUATGT_MCP_ALLOWED_HOSTS", "").split(",")
                if h.strip()
            ),
        )
        if min(settings.rate_per_minute, settings.rate_per_day,
               settings.max_concurrent_asks, settings.ask_per_day_total,
               settings.mcp_rate_per_minute) < 1:  # fmt: skip
            raise ValueError(
                "LUATGT_RATE_*, LUATGT_MAX_CONCURRENT_ASKS, "
                "LUATGT_ASK_PER_DAY_TOTAL and LUATGT_MCP_RATE_PER_MINUTE must be >= 1"
            )
        return settings


class RateLimiter:
    """Per-key limits: a sliding minute and a fixed UTC day. Only accepted
    requests count.
    shortcut: in memory, so one replica and reset on restart; move to the
    DB or Redis if the API ever runs more than one replica."""

    def __init__(
        self, per_minute: int, per_day: int, clock: Callable[[], float]
    ) -> None:
        self.per_minute, self.per_day, self.clock = per_minute, per_day, clock
        self.minute: dict[str, deque[float]] = {}
        self.day: dict[str, tuple[int, int]] = {}  # key -> (day number, count)
        self.today = int(clock() // 86400)
        self.lock = threading.Lock()

    def acquire(self, key: str) -> int | None:
        """None when allowed, else the seconds to wait."""
        now = self.clock()
        today = int(now // 86400)
        with self.lock:
            if today != self.today:  # once a day: forget idle keys, keep live minutes
                self.today = today
                self.day = {k: v for k, v in self.day.items() if v[0] == today}
                self.minute = {
                    k: q for k, q in self.minute.items() if q and q[-1] > now - 60
                }
            hits = self.minute.setdefault(key, deque())
            while hits and hits[0] <= now - 60:
                hits.popleft()
            day, count = self.day.get(key, (today, 0))
            if day != today:
                count = 0
            if count >= self.per_day:
                return max(1, math.ceil((today + 1) * 86400 - now))
            if len(hits) >= self.per_minute:
                return max(1, math.ceil(hits[0] + 60 - now))
            hits.append(now)
            self.day[key] = (today, count + 1)
            return None


def _client_ip(request: Request, trusted_proxy: bool) -> str:
    if trusted_proxy:
        # the ingress appends the real peer last; earlier hops, and earlier
        # header fields, are whatever the client sent
        fields = request.headers.getlist("x-forwarded-for")
        if fields and (last := fields[-1].rsplit(",", 1)[-1].strip()):
            return last
    return request.client.host if request.client else "unknown"


class _Slot:
    """One concurrent-ask slot, released exactly once by whoever ends the ask."""

    def __init__(self, slots: threading.BoundedSemaphore) -> None:
        self.slots = slots
        self.held = True
        self.lock = threading.Lock()

    def release(self) -> None:
        with self.lock:
            if self.held:
                self.held = False
                self.slots.release()


class _Disconnected(Exception):
    """The SSE client went away; stops the pipeline thread."""


def _no_nul(value: str | None, *loc: str) -> None:
    if value is not None and "\0" in value:  # Postgres text cannot hold NUL
        raise RequestValidationError(
            [{"loc": loc, "msg": "NUL character", "type": "value_error"}]
        )


def _sse(event: str, data: Any) -> str:
    return (
        f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"
    )


def _load_mcp_context(app: FastAPI, reader: Any) -> None:
    """Build `/mcp`'s context in the background: matching encodes every
    violation record (minutes on CPU without the vector cache), and `/api/*`
    must not wait for it; `/mcp` answers "warming up" until it is set."""
    from luatgt.agent.backends import served_context

    def load() -> None:
        try:
            app.state.mcp_context = served_context(app.state.pipeline, reader)
            log.info("/mcp context ready")
        except Exception:
            log.exception("/mcp context failed to load; /mcp stays warming up")

    threading.Thread(target=load, name="mcp-context", daemon=True).start()


def create_app(
    pipeline: Pipeline | None = None,
    today: Callable[[], date] = date.today,
    store: Store | None = None,
    tracer: Tracer | None = None,
    settings: Settings | None = None,
    clock: Callable[[], float] = time.time,
    mcp_context: ToolContext | Callable[[], ToolContext] | None = None,
) -> FastAPI:
    """`mcp_context` mounts `/mcp` over it; without one, `/mcp` is mounted only
    when `LUATGT_MCP_DATABASE_URL` names the read-only role (SPEC §17.5)."""
    settings = settings or Settings.from_env()
    limiter = RateLimiter(settings.rate_per_minute, settings.rate_per_day, clock)
    # history, violations, feedback: no LLM cost, but DB rows and scans
    light = RateLimiter(60, 60 * 60 * 24, clock)
    # no database (tests, local runs): per process, so reset by a restart
    everyone = RateLimiter(10**9, settings.ask_per_day_total, clock)

    def spend_ask(request: Request) -> int | None:
        """None when the day's global cap allows one more ask, else the wait."""
        take = getattr(getattr(request.app.state, "store", None), "take_ask", None)
        if take is None:  # also older test stores without the counter
            return everyone.acquire("all")
        now = clock()
        day = int(now // 86400)
        if take(date.fromordinal(EPOCH + day), settings.ask_per_day_total):
            return None
        return max(1, math.ceil((day + 1) * 86400 - now))

    slots = threading.BoundedSemaphore(settings.max_concurrent_asks)
    mcp_url = os.environ.get("LUATGT_MCP_DATABASE_URL", "")
    mcp_limiter = RateLimiter(settings.mcp_rate_per_minute, 10**9, clock)
    mcp_server = None
    if mcp_context is not None or mcp_url:
        from luatgt.mcp.server import build_server

        def served() -> ToolContext | None:
            base: ToolContext | None = getattr(app.state, "mcp_context", None)
            return None if base is None else replace(base, current=today())

        mcp_server = build_server(
            mcp_context if mcp_context is not None else served, slots
        )

    def throttle(request: Request, which: RateLimiter) -> None:
        wait = which.acquire(_client_ip(request, settings.trusted_proxy))
        if wait is not None:
            raise HTTPException(
                429, "too many requests", headers={"Retry-After": str(wait)}
            )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.pipeline = pipeline or build_pipeline()
        db = getattr(getattr(app.state.pipeline, "dense", None), "db", None)
        app.state.store = store
        if store is None and db is not None:
            from luatgt.db.store import PgStore

            app.state.store = PgStore(db)
        app.state.tracer = tracer or make_tracer()
        try:
            async with AsyncExitStack() as stack:
                if mcp_manager is not None:
                    if mcp_context is None:  # served: reads with the reader role
                        from luatgt.db.store import open_reader

                        reader = open_reader(mcp_url)  # a bad URL fails startup
                        stack.callback(reader.close)
                        _load_mcp_context(app, reader)
                    await stack.enter_async_context(mcp_manager.run())
                yield
        finally:
            close = getattr(db, "close", None)
            if pipeline is None and close is not None:
                close()  # the pool build_pipeline opened

    mcp_manager = None
    mcp_routes = []
    if mcp_server is not None:
        from luatgt.mcp.http import mcp_route

        route, mcp_manager = mcp_route(
            mcp_server,
            settings.mcp_allowed_hosts,
            settings.cors_origins,
            lambda ip: mcp_limiter.acquire(ip),
            lambda request: _client_ip(request, settings.trusted_proxy),
        )
        mcp_routes.append(route)
        if not settings.mcp_allowed_hosts:
            log.warning(
                "/mcp serves localhost only: set LUATGT_MCP_ALLOWED_HOSTS to "
                "the public host name"
            )

    app = FastAPI(title="LuatGT-RAG", version="0.1.0", lifespan=lifespan)
    app.state.slots = slots  # shared by /api/ask and the /mcp rerank tools
    app.router.routes.extend(mcp_routes)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
            expose_headers=["Retry-After"],  # the SPA reads how long to wait
        )

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        # the default echoes `input`: a 1 MB question would come back whole
        detail = [
            {k: e[k] for k in ("loc", "msg", "type") if k in e} for e in exc.errors()
        ]
        return JSONResponse({"detail": detail}, status_code=422)

    def get_store(request: Request) -> Store:
        found: Store | None = getattr(request.app.state, "store", None)
        if found is None:
            raise HTTPException(503, "no database configured")
        return found

    def trace(
        request: Request,
        trace_id: str,
        body: AskRequest,
        out: Any,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        try:
            request.app.state.tracer.record(
                trace_id=trace_id,
                question=body.question,
                as_of=body.as_of,
                response=out,
                **(details or {}),
            )
        except Exception:  # tracing must never fail an answer
            log.exception("tracing failed (trace %s)", trace_id)

    @app.get("/api/health")
    async def health() -> dict[str, str]:  # on the loop: asks hold the workers
        return {"status": "ok"}

    # sync handler: FastAPI runs it in a worker thread, so CPU models do not
    # block the event loop
    @app.post("/api/ask", response_model=AskResponse)
    def ask(body: AskRequest, request: Request) -> Any:
        if not slots.acquire(blocking=False):  # before the quota: a 503 costs none
            raise HTTPException(
                503, "busy, try again shortly", headers={"Retry-After": "5"}
            )
        slot = _Slot(slots)
        streaming = False
        try:
            throttle(request, limiter)  # per IP first: its refusals spend no global ask
            if (wait := spend_ask(request)) is not None:
                raise HTTPException(
                    429, "daily limit reached", headers={"Retry-After": str(wait)}
                )
            trace_id = uuid.uuid4().hex
            current = today()
            app_pipeline = request.app.state.pipeline
            known = getattr(app_pipeline, "corpus_ids", None)
            if body.stream:  # the stream owns the slot from here
                events = stream(
                    request, body, app_pipeline, current, trace_id, known, slot
                )
                # a body Starlette never iterates (client gone before the
                # headers) is collected without running: free the slot then
                weakref.finalize(events, slot.release)
                streaming = True
                return StreamingResponse(
                    events,
                    media_type="text/event-stream",
                    headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
                )
            try:
                started = time.perf_counter()
                gen = app_pipeline.answer(body.question, current, as_of=body.as_of)
                latency = time.perf_counter() - started
            except Exception:  # LLM or model failure: no internals to the client
                log.exception("ask failed (trace %s)", trace_id)
                trace(request, trace_id, body, {"error": "upstream failure"})
                raise HTTPException(
                    502, f"upstream failure, trace_id {trace_id}"
                ) from None
        finally:
            if not streaming:
                slot.release()
        out = respond(gen, current, trace_id, known)
        trace(
            request, trace_id, body, out.model_dump(mode="json"),
            trace_details(gen, latency),
        )  # fmt: skip
        return out

    async def stream(
        request: Request,
        body: AskRequest,
        app_pipeline: Pipeline,
        current: date,
        trace_id: str,
        known: Collection[str] | None,
        slot: _Slot,
    ) -> AsyncIterator[str]:
        """Runs the pipeline in a thread; its callbacks feed this generator.
        A client that disconnects stops the pipeline at its next token."""
        loop = asyncio.get_running_loop()
        events: asyncio.Queue[tuple[str, Any]] = asyncio.Queue()
        gone = threading.Event()
        worker_started = threading.Event()

        def put(event: str, data: Any) -> None:
            if gone.is_set():
                if event in ("token", "retry"):
                    raise _Disconnected  # unwinds the pipeline: no more LLM work
                return
            try:
                loop.call_soon_threadsafe(events.put_nowait, (event, data))
            except RuntimeError:  # the loop closed (shutdown) under a finished client
                pass

        def run() -> None:
            worker_started.set()
            started = time.perf_counter()
            try:
                gen = app_pipeline.answer(
                    body.question,
                    current,
                    as_of=body.as_of,
                    on_token=lambda t: put("token", {"text": t}),
                    on_retry=lambda: put("retry", {}),
                )
                latency = time.perf_counter() - started
                out = respond(gen, current, trace_id, known).model_dump(mode="json")
                trace(request, trace_id, body, out, trace_details(gen, latency))
                put("done", out)
            except _Disconnected:
                trace(request, trace_id, body, {"error": "client disconnected"})
            except Exception:
                log.exception("ask failed (trace %s)", trace_id)
                trace(request, trace_id, body, {"error": "upstream failure"})
                detail = f"upstream failure, trace_id {trace_id}"
                put("error", {"detail": detail, "trace_id": trace_id})
            finally:
                slot.release()

        try:
            threading.Thread(target=run, daemon=True).start()
            while True:
                event, data = await events.get()
                yield _sse(event, data)
                if event in ("done", "error"):
                    return
        finally:  # done, or cancelled by Starlette on a client disconnect
            gone.set()
            if not worker_started.is_set():  # the worker never ran: free its slot
                slot.release()

    @app.get("/api/provisions/{provision_id:path}/history")
    def history(provision_id: str, request: Request) -> dict[str, Any]:
        _no_nul(provision_id, "path", "provision_id")
        throttle(request, light)
        versions = get_store(request).history(provision_id)
        if versions is None:
            raise HTTPException(404, "unknown provision")
        return {"provision_id": provision_id, "versions": versions}

    @app.get("/api/violations")
    def violations(
        request: Request,
        vehicle_type: str | None = None,
        tag: str | None = Query(default=None, max_length=200),
        as_of: date | None = None,
        limit: int = Query(default=100, ge=1, le=500),
    ) -> dict[str, Any]:
        _no_nul(tag, "query", "tag")
        throttle(request, light)
        if vehicle_type is not None and vehicle_type not in VEHICLE_TYPES:
            raise RequestValidationError(
                [{"loc": ("query", "vehicle_type"), "msg": "unknown vehicle type",
                  "type": "value_error"}]
            )  # fmt: skip
        day = as_of or today()
        found = get_store(request).violations(vehicle_type, tag or None, day, limit)
        return {"as_of": day, "violations": [asdict(v) for v in found]}

    @app.post("/api/feedback", status_code=204)
    def feedback(body: FeedbackRequest, request: Request) -> Response:
        throttle(request, light)
        get_store(request).add_feedback(body.trace_id, body.rating, body.comment)
        try:  # US-07 AC1: the rating shows on the answer's Langfuse trace
            request.app.state.tracer.score(
                trace_id=body.trace_id, rating=body.rating, comment=body.comment
            )
        except Exception:  # the row is saved; tracing must not fail it
            log.exception("feedback tracing failed (trace %s)", body.trace_id)
        return Response(status_code=204)

    return app


app = create_app()
