"""Regression tests for the M6a step 4 review findings."""

from __future__ import annotations

import asyncio
import json
import re
from threading import Event
from typing import TYPE_CHECKING
from unittest.mock import create_autospec

from fastapi.testclient import TestClient
from test_m6a_step4 import (
    ANSWER,
    ASK,
    FEEDBACK,
    HISTORY,
    TODAY,
    FakePipeline,
    FakeStore,
    FakeTracer,
)

from luatgt.api import main as api

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import date

    from starlette.types import Message, Scope

    from luatgt.generation.generate import Generated


def test_forwarded_ip() -> None:
    # Review criterion 1, M6a backend plan step 4 and SPEC §8.4.
    app = api.create_app(
        pipeline=FakePipeline(),
        settings=api.Settings(trusted_proxy=True),
        clock=lambda: 20_000 * 86_400,
    )
    with TestClient(app) as client:
        status_codes = [
            client.post(
                "/api/ask",
                json=ASK,
                headers=[
                    ("x-forwarded-for", f"1.1.1.{index}"),
                    ("x-forwarded-for", "9.9.9.9"),
                ],
            ).status_code
            for index in range(1, 12)
        ]
        other_hop = client.post(
            "/api/ask",
            json=ASK,
            headers=[
                ("x-forwarded-for", "1.1.1.1"),
                ("x-forwarded-for", "9.9.9.9, 8.8.8.8"),
            ],
        )
    assert status_codes == [200] * 10 + [429], (
        "The last header field must determine the quota"
    )
    assert other_hop.status_code == 200, "A different last hop must get its own quota"


def test_sse_disconnect() -> None:
    # Review criterion 2 and the M6a backend plan SSE decision of 2026-12-05.
    disconnected = Event()
    pipeline_finished = Event()
    trace_recorded = Event()
    successful_tokens: list[str] = []
    token_sent = asyncio.Event()
    first_piece = ANSWER[:20]

    class DisconnectPipeline(FakePipeline):
        def answer(
            self,
            question: str,
            today: date,
            as_of: date | None = None,
            on_token: Callable[[str], None] | None = None,
            on_retry: Callable[[], None] | None = None,
        ) -> Generated:
            try:
                assert on_token is not None
                on_token(first_piece)
                successful_tokens.append(first_piece)
                assert disconnected.wait(2), "ASGI did not deliver a disconnect"
                for _ in range(1000):
                    on_token(ANSWER[20:])
                    successful_tokens.append(ANSWER[20:])
                return super().answer(question, today, as_of)
            finally:
                pipeline_finished.set()

    class DisconnectTracer(FakeTracer):
        def record(self, **kwargs: object) -> None:
            super().record(**kwargs)
            trace_recorded.set()

    tracer = DisconnectTracer()
    app = api.create_app(
        pipeline=DisconnectPipeline(),
        today=lambda: TODAY,
        tracer=tracer,
        settings=api.Settings(),
    )

    async def request_until_first_token() -> None:
        body = json.dumps({**ASK, "stream": True}).encode()
        scope: Scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/api/ask",
            "query_string": b"",
            "headers": [(b"content-type", b"application/json")],
            "client": ("192.0.2.1", 1234),
        }

        async def receive() -> Message:
            nonlocal body
            if body:
                message: Message = {
                    "type": "http.request",
                    "body": body,
                    "more_body": False,
                }
                body = b""
                return message
            await token_sent.wait()
            # Let the ASGI listener handle the disconnect before the worker resumes.
            asyncio.get_running_loop().call_later(0.05, disconnected.set)
            return {"type": "http.disconnect"}

        async def send(message: Message) -> None:
            if message["type"] == "http.response.start":
                assert message["status"] == 200
            if (
                message["type"] == "http.response.body"
                and b"event: token" in message["body"]
            ):
                token_sent.set()

        async with asyncio.timeout(2):
            await app(scope, receive, send)
            assert token_sent.is_set(), "The app sent no token before disconnect"
            assert await asyncio.to_thread(pipeline_finished.wait, 2), (
                "Pipeline kept running"
            )
            assert disconnected.is_set(), (
                "The disconnect signal never reached the worker"
            )
            assert await asyncio.to_thread(trace_recorded.wait, 2), (
                "Disconnect was not traced"
            )

    async def run_with_lifespan() -> None:
        async with app.router.lifespan_context(app):
            await request_until_first_token()

    asyncio.run(run_with_lifespan())
    assert (len(successful_tokens), len(tracer.calls)) == (1, 1), (
        "Only the first token callback may succeed, and the disconnected request needs one trace"
    )
    assert re.fullmatch(r"[0-9a-f]{32}", tracer.calls[0]["trace_id"])
    assert tracer.calls[0]["question"] == ASK["question"]


def test_limiter_at_midnight() -> None:
    # Review criterion 3, M6a backend plan rate limit decision of 2026-12-05 and SPEC §8.4.
    midnight = 20_000 * 86_400
    now = midnight - 30
    app = api.create_app(
        pipeline=FakePipeline(), settings=api.Settings(), clock=lambda: now
    )

    with TestClient(app) as client:
        for _ in range(10):
            assert client.post("/api/ask", json=ASK).status_code == 200
        now = midnight + 5
        within_minute = client.post("/api/ask", json=ASK)
        now = midnight + 31
        after_minute = client.post("/api/ask", json=ASK)

    assert (within_minute.status_code, after_minute.status_code) == (429, 200)


def test_cors_wildcard() -> None:
    # Review criterion 4 and SPEC §8.2 require a specific SPA origin.
    allowed_origin = "https://a.example"
    api.Settings.from_env({"LUATGT_CORS_ORIGINS": allowed_origin})
    accepted = []
    for origins in ("*", f"{allowed_origin},*"):
        try:
            api.Settings.from_env({"LUATGT_CORS_ORIGINS": origins})
        except ValueError:
            continue
        accepted.append(origins)
    assert not accepted, f"CORS configuration accepted wildcard origins: {accepted}"


def test_nul_bytes() -> None:
    # Review criterion 5, for the endpoints in the M6a backend plan step 4.
    store = create_autospec(FakeStore, instance=True)
    for method in (store.violations, store.history, store.add_feedback):
        method.side_effect = ValueError("SQL text cannot contain a NUL byte")
    app = api.create_app(pipeline=FakePipeline(), store=store, settings=api.Settings())

    with TestClient(app, raise_server_exceptions=False) as client:
        statuses = {
            "violations tag": client.get("/api/violations?tag=a%00b").status_code,
            "history id": client.get(
                HISTORY.replace("/history", "%00/history")
            ).status_code,
            "feedback comment": client.post(
                "/api/feedback",
                json={**FEEDBACK, "comment": "Giải thích\u0000 rõ ràng"},
            ).status_code,
        }
    assert (statuses, store.mock_calls) == (dict.fromkeys(statuses, 422), [])
