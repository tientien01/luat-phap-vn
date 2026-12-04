"""FastAPI app (SPEC §9, plan M5 step 7): `POST /api/ask` runs the E9 pipeline,
`GET /api/health`. Streaming, feedback, history and violations are M6.

Run: uv run --group embed --env-file .env uvicorn luatgt.api.main:app
Environment: AZURE_OPENAI_* as in eval (AZURE_OPENAI_ANSWER_DEPLOYMENT)."""

import json
import logging
import os
import re
import uuid
from collections.abc import AsyncIterator, Callable, Collection
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

from luatgt.generation.citations import parse_citations
from luatgt.generation.generate import Generated, Pipeline
from luatgt.generation.prompts import cite
from luatgt.generation.verify import raw_ids
from luatgt.ingest.index import doc_label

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

    @field_validator("stream")
    @classmethod
    def _no_stream(cls, v: bool) -> bool:
        if v:
            raise ValueError("streaming is not available yet")
        return v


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
    refused = gen.refusal is not None or gen.text.strip().upper().startswith(
        "KHÔNG TÌM THẤY QUY ĐỊNH"
    )
    return AskResponse(
        answer=MESSAGES.get(gen.refusal, MESSAGES[None]) if refused else gen.text,
        as_of_used=as_of,
        intent=gen.query.intent if gen.query else None,
        citations=[] if refused else citations(gen, known),  # US-05 AC3
        structured=(
            None if refused or not gen.records else [asdict(r) for r in gen.records]
        ),
        confidence="low" if refused or gen.confidence == "low" else "high",
        trace_id=trace_id,
    )


def build_pipeline() -> Pipeline:
    """The E9 configuration over the local corpus, with the ONNX int8 models
    (`models/export_onnx.py`; user choice, plan M6a step 2): no torch."""
    deployment = os.environ.get("AZURE_OPENAI_ANSWER_DEPLOYMENT", "")
    if not deployment:  # checked before minutes of model loading
        raise RuntimeError("AZURE_OPENAI_ANSWER_DEPLOYMENT is not set")
    from luatgt.ingest.extract import load_violations
    from luatgt.ingest.index import load_chunks
    from luatgt.llm import AzureChat
    from luatgt.retrieval import embed
    from luatgt.retrieval.embed import OnnxEmbedder, encode_cached
    from luatgt.retrieval.expand import load_graph
    from luatgt.retrieval.hybrid import Bm25, Dense
    from luatgt.retrieval.rerank import OnnxReranker

    chat = AzureChat(deployment)
    embedder = OnnxEmbedder(embed.SERVING_DIR, embed.SERVING_MAX)
    url = os.environ.get("DATABASE_URL")
    if url:  # Postgres + pgvector (plan M6a step 3)
        from psycopg_pool import ConnectionPool

        from luatgt.db import store

        pool = ConnectionPool(  # check: Azure drops idle connections
            url,
            min_size=1,
            max_size=4,
            kwargs={"connect_timeout": 10},  # a dead host fails instead of hanging
            check=ConnectionPool.check_connection,
            open=True,
        )
        with pool.connection() as conn:
            store.check_embedder(conn, embedder.name)
            chunks = store.read_chunks(conn)
            ids = store.read_corpus_ids(conn)
            graph = store.read_graph(conn)
            records = store.read_violations(conn)
        dense: Dense = store.PgDense(pool, embedder)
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
    )


def create_app(
    pipeline: Pipeline | None = None, today: Callable[[], date] = date.today
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.pipeline = pipeline or build_pipeline()
        yield

    app = FastAPI(title="LuatGT-RAG", version="0.1.0", lifespan=lifespan)

    @app.exception_handler(RequestValidationError)
    async def invalid(_: Request, exc: RequestValidationError) -> JSONResponse:
        # the default echoes `input`: a 1 MB question would come back whole
        detail = [
            {k: e[k] for k in ("loc", "msg", "type") if k in e} for e in exc.errors()
        ]
        return JSONResponse({"detail": detail}, status_code=422)

    @app.get("/api/health")
    async def health() -> dict[str, str]:  # on the loop: asks hold the workers
        return {"status": "ok"}

    # sync handler: FastAPI runs it in a worker thread, so CPU models do not
    # block the event loop
    @app.post("/api/ask", response_model=AskResponse)
    def ask(body: AskRequest, request: Request) -> AskResponse:
        trace_id = uuid.uuid4().hex
        current = today()
        try:
            gen = request.app.state.pipeline.answer(
                body.question, current, as_of=body.as_of
            )
        except Exception:  # LLM or model failure: no internals to the client
            log.exception("ask failed (trace %s)", trace_id)
            raise HTTPException(502, f"upstream failure, trace_id {trace_id}") from None
        known = getattr(request.app.state.pipeline, "corpus_ids", None)
        return respond(gen, current, trace_id, known)

    return app


app = create_app()
