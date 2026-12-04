"""Regression tests for the M6a round-2 cleanup findings."""

from __future__ import annotations

import asyncio
import gc
import json
import threading
from contextlib import nullcontext
from typing import TYPE_CHECKING
from unittest.mock import Mock

import psycopg_pool
import pytest
from fastapi.testclient import TestClient
from starlette.requests import ClientDisconnect
from test_m6a_api_int8 import serving_models  # noqa: F401 - pytest fixture
from test_m6a_step4 import (
    ASK,
    CHUNK,
    PROVISION_ID,
    TODAY,
    FakeTracer,
    StreamingPipeline,
)

from luatgt.api import main as api
from luatgt.db import store

if TYPE_CHECKING:
    from starlette.types import Message, Scope


def test_stream_never_started_frees_slot() -> None:
    # Round-2 criterion 1 and docs/plans/active/m6a-backend.md (ask slots).
    app = api.create_app(
        pipeline=StreamingPipeline(),
        today=lambda: TODAY,
        tracer=FakeTracer(),
        settings=api.Settings(max_concurrent_asks=1),
    )

    async def disconnect_on_response_start() -> None:
        request = iter(
            [
                {
                    "type": "http.request",
                    "body": json.dumps({**ASK, "stream": True}).encode(),
                    "more_body": False,
                }
            ]
        )
        scope: Scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.4"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/ask",
            "query_string": b"",
            "headers": [(b"content-type", b"application/json")],
            "client": ("192.0.2.1", 1234),
        }
        statuses: list[int] = []

        async def receive() -> Message:
            return next(request, {"type": "http.disconnect"})

        async def send(message: Message) -> None:
            assert message["type"] == "http.response.start", message
            statuses.append(message["status"])
            raise BrokenPipeError("client disconnected before reading the stream")

        async with asyncio.timeout(5):
            try:
                await app(scope, receive, send)
            except (BrokenPipeError, ClientDisconnect):
                pass
        assert statuses == [200]

    with TestClient(app, client=("192.0.2.1", 1234)) as client:
        asyncio.run(disconnect_on_response_start())
        gc.collect()
        response = client.post("/api/ask", json=ASK)

    assert response.status_code == 200, response.text


def test_worker_start_failure_frees_slot(monkeypatch: pytest.MonkeyPatch) -> None:
    # Round-2 criterion 2 and docs/plans/active/m6a-backend.md (ask slots).
    app = api.create_app(
        pipeline=StreamingPipeline(),
        today=lambda: TODAY,
        tracer=FakeTracer(),
        settings=api.Settings(max_concurrent_asks=1),
    )
    start = Mock(side_effect=RuntimeError("stream worker could not start"))

    class FailingThread(threading.Thread):
        def start(self) -> None:
            start()

    with TestClient(app, raise_server_exceptions=False) as client:
        with monkeypatch.context() as worker:
            worker.setattr(
                api, "threading", Mock(wraps=threading, Thread=FailingThread)
            )
            client.post("/api/ask", json={**ASK, "stream": True})
        start.assert_called_once_with()
        response = client.post("/api/ask", json=ASK)

    assert response.status_code == 200, response.text


@pytest.mark.parametrize("stream", [False, True], ids=["json", "sse"])
def test_preparation_failure_frees_slot(stream: bool) -> None:
    # Round-2 criterion 3 and docs/plans/active/m6a-backend.md (ask slots).
    today = Mock(side_effect=[RuntimeError("date unavailable"), TODAY])
    app = api.create_app(
        pipeline=StreamingPipeline(),
        today=today,
        tracer=FakeTracer(),
        settings=api.Settings(max_concurrent_asks=1),
    )

    with TestClient(app, raise_server_exceptions=False) as client:
        failed = client.post("/api/ask", json={**ASK, "stream": stream})
        assert 500 <= failed.status_code < 600, failed.text
        today.assert_called_once_with()
        response = client.post("/api/ask", json=ASK)

    assert response.status_code == 200, response.text


@pytest.mark.usefixtures("serving_models")
def test_pool_closed_on_empty_records(monkeypatch: pytest.MonkeyPatch) -> None:
    # Round-2 criterion 4 and docs/plans/active/m6a-backend.md (failed startup).
    connection = object()
    pool = Mock()
    pool.connection.return_value = nullcontext(connection)
    monkeypatch.setenv("DATABASE_URL", "postgresql://unused.invalid/luatgt")
    monkeypatch.setattr(psycopg_pool, "ConnectionPool", Mock(return_value=pool))
    monkeypatch.setattr(store, "check_embedder", Mock())
    monkeypatch.setattr(store, "read_chunks", Mock(return_value=[CHUNK]))
    monkeypatch.setattr(store, "read_corpus_ids", Mock(return_value={PROVISION_ID}))
    monkeypatch.setattr(store, "read_graph", Mock(return_value={}))
    read_violations = Mock(return_value=[])
    monkeypatch.setattr(store, "read_violations", read_violations)

    with pytest.raises(RuntimeError, match=r"(?i)violation"):
        api.build_pipeline()

    read_violations.assert_called_once_with(connection)
    pool.close.assert_called_once_with()
