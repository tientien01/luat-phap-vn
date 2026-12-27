"""Acceptance tests for the rest of SPEC §9 and step 3 regressions."""

from __future__ import annotations

import json
import os
import re
import sys
from dataclasses import asdict, replace
from datetime import date, timedelta
from importlib import import_module
from importlib.util import find_spec
from typing import TYPE_CHECKING
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from test_api import (
    ANSWER,
    CHUNK,
    GENERATED,
    PROVISION_ID,
    QUESTION,
    RECORD,
    TODAY,
    FakePipeline,
)
from test_m6a_step1 import Search, _pipeline
from test_m6a_step3 import (
    AMENDING_DECREE,
    AMENDMENT,
    CONTENT_COLUMNS,
    LAW,
    MOTORBIKE,
    START,
    CorpusEmbedder,
    insert_feedback,
    load_corpus,
)
from test_m6a_step3 import (
    corpus as step3_corpus,
)
from test_m6a_step3 import (
    database as step3_database,  # noqa: F401 - pytest fixture
)

from luatgt.api import main as api
from luatgt.generation.citations import REFUSAL
from luatgt.ingest.extract import load_violations
from luatgt.llm import FakeChat

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator
    from pathlib import Path

    from httpx import Response
    from test_m6a_step3 import Corpus, Database

    from luatgt.generation.generate import Generated
    from luatgt.ingest.extract import Violation


ASK = {"question": QUESTION}
# Register the step 3 fixture under its original name.
corpus = step3_corpus
HISTORY = f"/api/provisions/{quote(PROVISION_ID, safe='')}/history"
TRACE_ID = "0123456789abcdef0123456789abcdef"
FEEDBACK = {"trace_id": TRACE_ID, "rating": 1, "comment": "Giải thích rõ ràng"}
ORIGIN = "https://traffic.example.test"
MOTORBIKE_RECORD = replace(RECORD, vehicle_type="motorbike")
HISTORY_ROW = {
    "provision_id": PROVISION_ID,
    "content": CHUNK.text,
    "valid_from": CHUNK.valid_from,
    "valid_to": CHUNK.valid_to,
    "amended_by": None,
}


class FakeStore:
    def __init__(self) -> None:
        self.lookups: list[tuple[str | None, str | None, date, int]] = []
        self.feedback: list[tuple[str, int, str | None]] = []

    def history(self, provision_id: str) -> list[dict] | None:
        return [HISTORY_ROW] if provision_id == PROVISION_ID else None

    def violations(
        self, vehicle_type: str | None, tag: str | None, as_of: date, limit: int
    ) -> list[Violation]:
        self.lookups.append((vehicle_type, tag, as_of, limit))
        return [MOTORBIKE_RECORD]

    def add_feedback(self, trace_id: str, rating: int, comment: str | None) -> None:
        self.feedback.append((trace_id, rating, comment))


class FakeTracer:
    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[dict] = []

    def record(self, **kwargs: object) -> None:
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("tracing unavailable")


class StreamingPipeline(FakePipeline):
    def answer(
        self,
        question: str,
        today: date,
        as_of: date | None = None,
        on_token: Callable[[str], None] | None = None,
        on_retry: Callable[[], None] | None = None,
    ) -> Generated:
        result = super().answer(question, today, as_of)
        if on_token and not result.refusal:
            on_token("Phạt tiền từ 5.000.000 đồng.")
            assert on_retry is not None
            on_retry()
            on_token(ANSWER[:20])
            on_token(ANSWER[20:])
        return result


def events(body: str) -> list[tuple[str, dict]]:
    frames = []
    for block in re.split(r"\r?\n\r?\n", body):
        fields = dict(line.split(": ", 1) for line in block.splitlines() if line)
        if fields:
            frames.append((fields["event"], json.loads(fields["data"])))
    return frames


@pytest.fixture(autouse=True)
def clean_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "LUATGT_RATE_PER_MINUTE",
        "LUATGT_RATE_PER_DAY",
        "LUATGT_TRUSTED_PROXY",
        "LUATGT_CORS_ORIGINS",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
    ):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def database(
    monkeypatch: pytest.MonkeyPatch, request: pytest.FixtureRequest
) -> Database:
    url = os.environ.get("LUATGT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set LUATGT_TEST_DATABASE_URL for Postgres + pgvector")
    monkeypatch.setenv("LUATGT_TEST_DATABASE_URL", url)
    return request.getfixturevalue("step3_database")


def test_app_seams() -> None:
    # Task card 1, M6a backend plan step 4.
    pipeline = FakePipeline()
    with TestClient(api.create_app(pipeline=pipeline)) as client:
        assert client.post("/api/ask", json=ASK).status_code == 200

    assert hasattr(api, "Settings"), "The API needs injectable Settings.from_env()"
    settings = api.Settings.from_env()
    # per-IP day limit 100 -> 20: user decision 2026-12-08; 40 since 2026-12-27
    assert (settings.rate_per_minute, settings.rate_per_day) == (10, 40)
    tracer = FakeTracer()
    app = api.create_app(
        pipeline=pipeline,
        today=lambda: TODAY,
        store=FakeStore(),
        tracer=tracer,
        settings=settings,
    )
    with TestClient(app) as client:
        response = client.post("/api/ask", json=ASK)
    assert response.status_code == 200
    assert response.json()["as_of_used"] == TODAY.isoformat()
    assert len(tracer.calls) == 1


def test_store_protocol(database: Database, corpus: Corpus) -> None:
    # Task card 2, SPEC §6 and M6a backend plan step 4.
    model = CorpusEmbedder()
    load_corpus(database, corpus, model)
    module = import_module("luatgt.db.store")
    assert hasattr(module, "PgStore"), "Step 4 requires PgStore"
    store = module.PgStore(database.conn)
    assert store.history(PROVISION_ID) == [
        {
            "provision_id": PROVISION_ID,
            "content": MOTORBIKE.text,
            "valid_from": START,
            "valid_to": AMENDMENT,
            "amended_by": None,
        },
        {
            "provision_id": PROVISION_ID,
            "content": f"{MOTORBIKE.text} theo quy định.",
            "valid_from": AMENDMENT,
            "valid_to": None,
            "amended_by": f"{AMENDING_DECREE}#D1",
        },
    ]
    assert store.history("168/2024/NĐ-CP#D999") is None

    current, other, previous = load_violations(corpus.violations)
    assert store.violations(None, None, START - timedelta(days=1), 10) == []
    assert store.violations(None, None, START, 10) == [other, previous]
    assert store.violations(None, None, AMENDMENT, 10) == [current, other]
    assert store.violations(None, None, AMENDMENT, 1) == [current]
    assert store.violations("motorbike", "ĐÈN TÍN HIỆU", AMENDMENT, 10) == [current]
    assert store.violations("car", None, AMENDMENT, 10) == []
    assert store.violations(None, "đỗ xe", AMENDMENT, 10) == []

    comment = FEEDBACK["comment"]
    store.add_feedback(TRACE_ID, -1, comment)
    query = "SELECT trace_id, rating, comment FROM feedback"
    assert database.conn.execute(query).fetchall() == [(TRACE_ID, -1, comment)]
    database.conn.commit()
    load_corpus(database, corpus, model)
    assert database.conn.execute(query).fetchall() == [(TRACE_ID, -1, comment)]


@pytest.mark.parametrize("with_store", [False, True], ids=["no-store", "stored"])
def test_provision_history(with_store: bool) -> None:
    # Task card 3, SPEC §9 provision history and §6 provision_versions.
    seams = {"store": FakeStore()} if with_store else {}
    app = api.create_app(pipeline=FakePipeline(), **seams)
    with TestClient(app) as client:
        response = client.get(HISTORY)
        if not with_store:
            assert response.status_code == 503, response.text
            return
        unknown = client.get(HISTORY.replace("D7.K7.c", "D999"))
    assert response.status_code == 200, response.text
    assert response.json() == {
        "provision_id": PROVISION_ID,
        "versions": [json.loads(json.dumps(HISTORY_ROW, default=date.isoformat))],
    }
    assert unknown.status_code == 404


@pytest.mark.parametrize("with_store", [False, True], ids=["no-store", "stored"])
def test_violations_lookup(with_store: bool) -> None:
    # Task card 4, SPEC §9 violations lookup and §6 violations.
    store = FakeStore()
    seams = {"store": store} if with_store else {}
    pipeline = FakePipeline(replace(GENERATED, records=(MOTORBIKE_RECORD,)))
    app = api.create_app(pipeline=pipeline, today=lambda: TODAY, **seams)
    with TestClient(app) as client:
        default = client.get("/api/violations")
        if not with_store:
            assert default.status_code == 503, default.text
            return
        assert default.status_code == 200, default.text
        ask = client.post("/api/ask", json=ASK)
        assert ask.status_code == 200
        structured = json.loads(
            json.dumps([asdict(MOTORBIKE_RECORD)], default=date.isoformat)
        )
        assert default.json() == {"as_of": TODAY.isoformat(), "violations": structured}
        assert default.json()["violations"] == ask.json()["structured"]

        explicit = client.get(
            "/api/violations",
            params={
                "vehicle_type": "motorbike",
                "tag": "đèn tín hiệu",
                "as_of": START.isoformat(),
                "limit": 500,
            },
        )
        assert explicit.status_code == 200
        assert explicit.json() == {"as_of": START.isoformat(), "violations": structured}
        assert client.get("/api/violations", params={"limit": 1}).status_code == 200
        for params in (
            {"limit": "0"},
            {"limit": "501"},
            {"as_of": "2025-02-30"},
            {"vehicle_type": "spaceship"},
        ):
            assert client.get("/api/violations", params=params).status_code == 422
    assert store.lookups == [
        (None, None, TODAY, 100),
        ("motorbike", "đèn tín hiệu", START, 500),
        (None, None, TODAY, 1),
    ]


@pytest.mark.parametrize("with_store", [False, True], ids=["no-store", "stored"])
def test_feedback(with_store: bool) -> None:
    # Task card 5, SPEC §9 feedback and §6 feedback.
    store = FakeStore()
    seams = {"store": store} if with_store else {}
    with TestClient(api.create_app(pipeline=FakePipeline(), **seams)) as client:
        response = client.post("/api/feedback", json=FEEDBACK)
        if not with_store:
            assert response.status_code == 503, response.text
            return
        assert response.status_code == 204, response.text
        assert response.content == b""
        ask = client.post("/api/ask", json=ASK)
        assert ask.status_code == 200
        trace_id = ask.json()["trace_id"]
        assert re.fullmatch(r"[0-9a-f]{32}", trace_id)
        assert (
            client.post(
                "/api/feedback", json={"trace_id": trace_id, "rating": -1}
            ).status_code
            == 204
        )
        assert (
            client.post(
                "/api/feedback", json={**FEEDBACK, "comment": "x" * 2000}
            ).status_code
            == 204
        )
        for invalid in (
            {"trace_id": TRACE_ID.upper()},
            {"trace_id": TRACE_ID[:-1]},
            {"trace_id": "g" + TRACE_ID[1:]},
            {"rating": 0},
            {"rating": 2},
            {"comment": "x" * 2001},
        ):
            assert (
                client.post("/api/feedback", json={**FEEDBACK, **invalid}).status_code
                == 422
            )
    assert store.feedback == [
        (TRACE_ID, 1, FEEDBACK["comment"]),
        (trace_id, -1, None),
        (TRACE_ID, 1, "x" * 2000),
    ]


@pytest.mark.parametrize("outcome", ["api-retry", "api-error", "pipeline"])
def test_sse(outcome: str) -> None:
    # Task card 6, SPEC §9 and M6a backend plan decision 2026-12-05.
    if outcome == "pipeline":
        assert_pipeline_streaming()
        return

    secret = "private pipeline exception text"
    pipeline = (
        StreamingPipeline(RuntimeError(secret))
        if outcome == "api-error"
        else StreamingPipeline()
    )
    with TestClient(api.create_app(pipeline=pipeline, today=lambda: TODAY)) as client:
        response = client.post("/api/ask", json={**ASK, "stream": True})
        assert response.status_code == 200, response.text
        assert response.headers["content-type"].split(";")[0] == "text/event-stream"
        frames = events(response.text)
        if outcome == "api-error":
            ((event, payload),) = frames
            assert event == "error"
            assert payload["detail"]
            assert re.fullmatch(r"[0-9a-f]{32}", payload["trace_id"])
            assert secret not in response.text
            return
        plain = client.post("/api/ask", json=ASK)

    assert frames[:-1] == [
        ("token", {"text": "Phạt tiền từ 5.000.000 đồng."}),
        ("retry", {}),
        ("token", {"text": ANSWER[:20]}),
        ("token", {"text": ANSWER[20:]}),
    ]
    event, done = frames[-1]
    assert event == "done"
    assert re.fullmatch(r"[0-9a-f]{32}", done["trace_id"])
    assert plain.status_code == 200
    assert {**done, "trace_id": plain.json()["trace_id"]} == plain.json()


def assert_pipeline_streaming() -> None:
    pieces = (ANSWER[:20], ANSWER[20:])
    bad_pieces = ("Phạt tiền từ ", "5.000.000 đồng.")
    attempts = iter((bad_pieces, pieces))
    timeline: list[tuple[str, str]] = []

    class StreamingChat(FakeChat):
        def stream(self, messages: list[dict[str, str]]) -> Iterator[str]:
            timeline.append(("stream", ""))
            yield from next(attempts)

    chat = StreamingChat(lambda _: ANSWER)
    pipeline = replace(
        _pipeline(Search({QUESTION: [0]}), rewrite=None),
        chat=chat,
        chunks=[replace(CHUNK, text=f"{ANSWER.split(' theo ', 1)[0]}\n{CHUNK.text}")],
        corpus_ids={PROVISION_ID},
    )
    plain = pipeline.answer(QUESTION, TODAY)
    assert (plain.text, plain.confidence, len(chat.calls), timeline) == (
        ANSWER,
        "high",
        1,
        [],
    )

    generated = pipeline.answer(
        QUESTION,
        TODAY,
        on_token=lambda piece: timeline.append(("token", piece)),
        on_retry=lambda: timeline.append(("retry", "")),
    )
    assert generated.text == ANSWER
    assert generated.confidence == "high"
    assert timeline == [
        ("stream", ""),
        ("token", bad_pieces[0]),
        ("token", bad_pieces[1]),
        ("retry", ""),
        ("stream", ""),
        ("token", pieces[0]),
        ("token", pieces[1]),
    ]
    assert len(chat.calls) == 1


@pytest.mark.parametrize("trusted", [False, True], ids=["direct-ip", "trusted-ingress"])
def test_rate_limit(trusted: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    # Task card 7, SPEC §8.4 and M6a backend plan decision 2026-12-05.
    monkeypatch.setenv("LUATGT_RATE_PER_MINUTE", "2")
    monkeypatch.setenv("LUATGT_RATE_PER_DAY", "3")
    if trusted:
        monkeypatch.setenv("LUATGT_TRUSTED_PROXY", "1")
    now = 20_000 * 86_400
    pipeline = StreamingPipeline()
    app = api.create_app(pipeline=pipeline, clock=lambda: now, store=FakeStore())
    peer = ("192.0.2.1", 1234)
    other_peer = peer if trusted else ("192.0.2.2", 1234)
    original = {"X-Forwarded-For": "198.51.100.10, 198.51.100.1"}
    forged = {
        "X-Forwarded-For": (
            "198.51.100.11, 198.51.100.1" if trusted else "198.51.100.2"
        )
    }
    other = {"X-Forwarded-For": "198.51.100.10, 198.51.100.2"}

    def assert_limited(response: Response) -> None:
        assert response.status_code == 429, response.text
        assert int(response.headers["Retry-After"]) >= 1

    with (
        TestClient(app, client=peer) as client,
        TestClient(app, client=other_peer) as other_client,
    ):
        assert client.post("/api/ask", json=ASK, headers=original).status_code == 200
        assert (
            client.post(
                "/api/ask", json={**ASK, "stream": True}, headers=original
            ).status_code
            == 200
        )
        assert_limited(client.post("/api/ask", json=ASK, headers=forged))
        assert len(pipeline.calls) == 2
        assert other_client.post("/api/ask", json=ASK, headers=other).status_code == 200
        assert client.get("/api/health", headers=original).status_code == 200
        assert (
            client.post("/api/feedback", json=FEEDBACK, headers=original).status_code
            == 204
        )

        now += 61
        assert client.post("/api/ask", json=ASK, headers=original).status_code == 200
        assert_limited(
            client.post("/api/ask", json={**ASK, "stream": True}, headers=original)
        )
        assert len(pipeline.calls) == 4

        now += 86_400
        assert client.post("/api/ask", json=ASK, headers=original).status_code == 200
        assert len(pipeline.calls) == 5


@pytest.mark.parametrize("configured", [False, True], ids=["empty", "allowlist"])
def test_cors(configured: bool, monkeypatch: pytest.MonkeyPatch) -> None:
    # Task card 8, SPEC §8.2 and M6a backend plan step 4.
    second = "https://preview.example.test"
    if configured:
        monkeypatch.setenv("LUATGT_CORS_ORIGINS", f"{ORIGIN},{second}")
    with TestClient(api.create_app(pipeline=FakePipeline())) as client:
        for origin in (ORIGIN, second, "https://unlisted.example.test"):
            preflight = client.options(
                "/api/ask",
                headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
            )
            actual = client.get("/api/health", headers={"Origin": origin})
            assert actual.status_code == 200
            if configured and origin in (ORIGIN, second):
                assert 200 <= preflight.status_code < 300
                assert preflight.headers["access-control-allow-origin"] == origin
                assert actual.headers["access-control-allow-origin"] == origin
            elif configured:
                assert "access-control-allow-origin" not in preflight.headers
                assert "access-control-allow-origin" not in actual.headers
            else:
                for response in (preflight, actual):
                    assert not any(
                        name.startswith("access-control-") for name in response.headers
                    )


@pytest.mark.parametrize(
    "mode",
    [
        "no-keys",
        "answered",
        "refused",
        "streamed-answer",
        "streamed-refusal",
        "tracer-error",
    ],
)
def test_tracing(mode: str, monkeypatch: pytest.MonkeyPatch) -> None:
    # Task card 9, SPEC §§8.1, 9 and M6a backend plan Langfuse decision.
    if mode == "no-keys":
        for name in tuple(sys.modules):
            if name == "langfuse" or name.startswith("langfuse."):
                monkeypatch.delitem(sys.modules, name)
        assert find_spec("luatgt.api.tracing"), (
            "Step 4 requires api.tracing.make_tracer"
        )
        make_tracer = import_module("luatgt.api.tracing").make_tracer
        for env in (
            {},
            {"LANGFUSE_PUBLIC_KEY": "public"},
            {"LANGFUSE_SECRET_KEY": "secret"},
            {"LANGFUSE_PUBLIC_KEY": "", "LANGFUSE_SECRET_KEY": "secret"},
        ):
            make_tracer(env).record(trace_id=TRACE_ID, question=QUESTION, response={})
            assert "langfuse" not in sys.modules
        return

    refusal = mode in {"refused", "streamed-refusal"}
    streaming = mode.startswith("streamed-")
    tracer = FakeTracer(fail=mode == "tracer-error")
    result = (
        replace(GENERATED, text=REFUSAL, refusal="out_of_scope")
        if refusal
        else GENERATED
    )
    app = api.create_app(pipeline=StreamingPipeline(result), tracer=tracer)
    request = {
        "question": "Thủ tục ly hôn?" if refusal else QUESTION,
        "stream": streaming,
    }
    with TestClient(app) as client:
        response = client.post("/api/ask", json=request)
    assert response.status_code == 200
    if streaming:
        event, body = events(response.text)[-1]
        assert event == "done"
    else:
        body = response.json()
    if refusal:
        assert body["citations"] == []
        assert body["confidence"] == "low"
    else:
        assert body["answer"] == ANSWER
    (record,) = tracer.calls
    assert re.fullmatch(r"[0-9a-f]{32}", body["trace_id"])
    assert record["trace_id"] == body["trace_id"]
    assert record["question"] == request["question"]
    assert record["response"] == body


def test_reload_safety(database: Database, corpus: Corpus) -> None:
    # Task card 10, step 3 reload-safety review finding.
    model = CorpusEmbedder()
    store = import_module("luatgt.db.store")
    load_corpus(database, corpus, model)
    chunks = store.read_chunks(database.conn)
    dense = store.PgDense(database.conn, model, chunks)
    before = dense.search(QUESTION, len(chunks))
    assert sorted(before) == list(range(len(chunks)))

    # Insert an earlier law file with one retrieval chunk and matching metadata.
    earlier_law = "15/2012/QH13"
    law = (corpus.folder / "03-law.json").read_text(encoding="utf-8")
    (corpus.folder / "00-law.json").write_text(
        law.replace(LAW, earlier_law), encoding="utf-8"
    )
    sources = corpus.sources.read_text(encoding="utf-8")
    law_source = sources[sources.index(f'- id: "{LAW}"') :]
    corpus.sources.write_text(
        sources + law_source.replace(LAW, earlier_law), encoding="utf-8"
    )
    load_corpus(database, corpus, model)
    reloaded = store.read_chunks(database.conn)
    assert reloaded[0].document_id == earlier_law
    assert [chunk.id for chunk in reloaded[1:]] == [chunk.id for chunk in chunks]
    assert [chunks[i].text for i in dense.search(QUESTION, len(reloaded))] == [
        chunks[i].text for i in before
    ]
    for position in before:
        assert dense.search(QUESTION, 1, allowed={position}) == [position]
    assert dense.search(QUESTION, 1, allowed=set()) == []


@pytest.mark.parametrize("with_json", [False, True], ids=["empty-folder", "no-chunks"])
def test_empty_input(
    database: Database, corpus: Corpus, tmp_path: Path, with_json: bool
) -> None:
    # Task card 11, step 3 empty-input review finding.
    from psycopg import sql

    model = CorpusEmbedder()
    load_corpus(database, corpus, model)
    insert_feedback(database.conn)
    database.conn.commit()

    def content_rows() -> dict:
        return {
            table: database.conn.execute(
                sql.SQL("SELECT row_to_json(t)::text FROM {} AS t ORDER BY 1").format(
                    sql.Identifier(table)
                )
            ).fetchall()
            for table in (*CONTENT_COLUMNS, "feedback")
        }

    before = content_rows()
    empty = tmp_path / "empty"
    empty.mkdir()
    if with_json:
        amendment = "02-amendment.json"
        (empty / amendment).write_bytes((corpus.folder / amendment).read_bytes())
    with pytest.raises(ValueError):
        load_corpus(database, replace(corpus, folder=empty), model)
    assert content_rows() == before


@pytest.mark.parametrize(
    "schema_exists", [False, True], ids=["fresh-db", "empty-chunks"]
)
def test_startup_checks(database: Database, schema_exists: bool) -> None:
    # Task card 12, step 3 startup-checks review finding and SPEC §8.1.
    if schema_exists:
        import_module("luatgt.db.schema").apply(database.conn)
    store = import_module("luatgt.db.store")
    with pytest.raises(RuntimeError, match=r"luatgt\.db\.load"):
        store.check_embedder(database.conn, CorpusEmbedder.name)
