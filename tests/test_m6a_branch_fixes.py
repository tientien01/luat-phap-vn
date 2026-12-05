"""Regression tests for the M6a branch review."""

from __future__ import annotations

import math
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from types import SimpleNamespace
from typing import TYPE_CHECKING, Self
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from httpx import Timeout
from test_llm import (
    MESSAGES,
    FakeAzureOpenAI,
    fake_openai,  # noqa: F401 - pytest fixture
)
from test_llm import env as azure_env  # noqa: F401 - pytest fixture
from test_m6a_api_int8 import serving_models  # noqa: F401 - pytest fixture
from test_m6a_step1b import MOTORBIKE, RECORDS, FixedEmbedder, FixedReranker
from test_m6a_step4 import (
    ANSWER,
    ASK,
    FEEDBACK,
    HISTORY,
    ORIGIN,
    TODAY,
    FakePipeline,
    FakeStore,
    FakeTracer,
    StreamingPipeline,
    events,
)

from eval.baselines.e import E
from luatgt.api import main as api
from luatgt.api import tracing
from luatgt.generation.citations import REFUSAL
from luatgt.ingest import extract
from luatgt.llm import AzureChat, FakeChat

if TYPE_CHECKING:
    from collections.abc import Callable
    from datetime import date

    from httpx import Response

    from luatgt.generation.generate import Generated


@pytest.mark.usefixtures("azure_env", "fake_openai")
def test_llm_timeouts() -> None:
    # Branch review criterion 1, stack-deployment.md §8.4.
    AzureChat("gpt-test")

    (client,) = FakeAzureOpenAI.instances
    timeout = client.init_kwargs.get("timeout")
    retries = client.init_kwargs.get("max_retries")
    timeouts = timeout.as_dict().values() if isinstance(timeout, Timeout) else [timeout]
    bounded_timeout = all(
        isinstance(seconds, (int, float))
        and math.isfinite(seconds)
        and 0 < seconds <= 120
        for seconds in timeouts
    )
    bounded_retries = isinstance(retries, int) and 0 <= retries <= 2
    assert bounded_timeout and bounded_retries, (
        "AzureOpenAI requires an explicit finite timeout of at most 120 s and at most 2 retries, "
        f"got timeout={timeout!r} and max_retries={retries!r}"
    )


@pytest.mark.parametrize("mode", ["settings", "json", "sse"])
def test_concurrent_asks(mode: str) -> None:
    # Branch review criterion 2, stack-deployment.md §8.4 and M6a plan step 4.
    if mode == "settings":
        assert getattr(api.Settings.from_env({}), "max_concurrent_asks", None) == 4
        return

    stream = mode == "sse"
    request = {**ASK, "stream": stream}
    entered = Event()
    release = Event()

    class BlockingPipeline(StreamingPipeline):
        def answer(
            self,
            question: str,
            today: date,
            as_of: date | None = None,
            on_token: Callable[[str], None] | None = None,
            on_retry: Callable[[], None] | None = None,
        ) -> Generated:
            result = super().answer(question, today, as_of, on_token, on_retry)
            if len(self.calls) == 1:
                entered.set()
                assert release.wait(10), "Test did not release the first ask"
            return result

    pipeline = BlockingPipeline()
    settings = api.Settings.from_env(
        {"LUATGT_MAX_CONCURRENT_ASKS": "1", "LUATGT_RATE_PER_MINUTE": "2"}
    )
    app = api.create_app(
        pipeline=pipeline,
        settings=settings,
        today=lambda: TODAY,
        clock=lambda: 20_000 * 86_400,
    )
    with TestClient(app) as client, ThreadPoolExecutor(max_workers=2) as workers:
        # Independent clients let the requests overlap even with a blocking handler.
        def ask_while_running() -> Response:
            return TestClient(app).post("/api/ask", json=request)

        first = workers.submit(ask_while_running)
        try:
            assert entered.wait(5), "First request did not enter the pipeline"
            overflow = workers.submit(ask_while_running).result(timeout=5)
            assert (overflow.status_code, len(pipeline.calls)) == (503, 1), (
                "The excess ask must return 503 without entering the pipeline"
            )
            assert overflow.headers.get("Retry-After")
        finally:
            release.set()

        completed = first.result(timeout=5)
        accepted = client.post("/api/ask", json=request)
        assert (completed.status_code, accepted.status_code) == (200, 200), (
            "Finishing the first ask must free the slot, and the 503 must preserve quota"
        )
        assert len(pipeline.calls) == 2
        if stream:
            assert [
                events(response.text)[-1][0] for response in (completed, accepted)
            ] == [
                "done",
                "done",
            ]
        assert client.post("/api/ask", json=request).status_code == 429


@pytest.mark.parametrize(
    "setting",
    ["LUATGT_RATE_PER_MINUTE", "LUATGT_RATE_PER_DAY", "LUATGT_MAX_CONCURRENT_ASKS"],
)
def test_settings_validation(setting: str) -> None:
    # Branch review criterion 3, stack-deployment.md §8.4 and M6a plan step 4.
    with pytest.raises(ValueError):
        api.Settings.from_env({setting: "0"})


@pytest.mark.parametrize("overflow_route", ["feedback", "violations", "history"])
def test_other_routes_limited(overflow_route: str) -> None:
    # Branch review criterion 4, stack-deployment.md §8.4 and M6a plan step 4.
    now = 20_000 * 86_400
    app = api.create_app(
        pipeline=FakePipeline(),
        store=FakeStore(),
        settings=api.Settings(rate_per_minute=2, trusted_proxy=True),
        clock=lambda: now,
    )
    ip = {"X-Forwarded-For": "192.0.2.1"}
    other_ip = {"X-Forwarded-For": "192.0.2.2"}
    with TestClient(app) as client:
        routes = {
            "feedback": ("POST", "/api/feedback", FEEDBACK, 204),
            "violations": ("GET", "/api/violations", None, 200),
            "history": ("GET", HISTORY, None, 200),
        }
        assert client.post("/api/ask", json=ASK, headers=ip).status_code == 200
        for _ in range(20):
            for method, path, body, expected in routes.values():
                assert (
                    client.request(method, path, json=body, headers=ip).status_code
                    == expected
                )
        method, path, body, expected = routes[overflow_route]
        overflow = client.request(method, path, json=body, headers=ip)
        assert overflow.status_code == 429, f"{path} accepted the 61st shared request"
        assert overflow.headers.get("Retry-After")
        assert (
            client.request(method, path, json=body, headers=other_ip).status_code
            == expected
        )
        assert client.post("/api/ask", json=ASK, headers=ip).status_code == 200
        assert client.post("/api/ask", json=ASK, headers=ip).status_code == 429
        now += 61
        assert (
            client.request(method, path, json=body, headers=ip).status_code == expected
        )


def test_cors_exposes_retry_after() -> None:
    # Branch review criterion 5, stack-deployment.md §8.2 and M6a plan step 4.
    settings = api.Settings.from_env(
        {"LUATGT_CORS_ORIGINS": ORIGIN, "LUATGT_RATE_PER_MINUTE": "1"}
    )
    app = api.create_app(
        pipeline=FakePipeline(), settings=settings, clock=lambda: 20_000 * 86_400
    )
    with TestClient(app) as client:
        headers = {"Origin": ORIGIN}
        assert client.post("/api/ask", json=ASK, headers=headers).status_code == 200
        response = client.post("/api/ask", json=ASK, headers=headers)

    assert response.status_code == 429
    assert response.headers.get("Retry-After")
    assert response.headers.get("Access-Control-Allow-Origin") == ORIGIN
    exposed = response.headers.get("Access-Control-Expose-Headers", "")
    assert "retry-after" in {header.strip().lower() for header in exposed.split(",")}


@pytest.mark.parametrize("mode", ["handler", "handler-error", "langfuse", "noop"])
def test_feedback_in_langfuse(mode: str, monkeypatch: pytest.MonkeyPatch) -> None:
    # Branch review criterion 6, user-stories.md US-07 AC1 and M6a plan step 4.
    if mode in {"handler", "handler-error"}:
        store = FakeStore()
        tracer = FakeTracer()
        score = Mock(
            side_effect=RuntimeError("tracer unavailable")
            if mode == "handler-error"
            else None
        )
        monkeypatch.setattr(tracer, "score", score, raising=False)
        app = api.create_app(
            pipeline=FakePipeline(), store=store, tracer=tracer, settings=api.Settings()
        )
        with TestClient(app) as client:
            response = client.post("/api/feedback", json=FEEDBACK)

        assert response.status_code == 204
        assert store.feedback == [
            (FEEDBACK["trace_id"], FEEDBACK["rating"], FEEDBACK["comment"])
        ]
        score.assert_called_once_with(**FEEDBACK)
        return

    sdk = Mock()
    monkeypatch.setitem(sys.modules, "langfuse", SimpleNamespace(Langfuse=sdk))
    keys = {"LANGFUSE_PUBLIC_KEY": "test-public", "LANGFUSE_SECRET_KEY": "test-secret"}
    tracer = tracing.make_tracer(keys if mode == "langfuse" else {})
    score = getattr(tracer, "score", None)
    assert callable(score), f"{type(tracer).__name__} must support feedback scoring"
    score(**FEEDBACK)

    if mode == "noop":
        sdk.assert_not_called()
    else:
        create_score = sdk.return_value.create_score
        create_score.assert_called_once()
        kwargs = create_score.call_args.kwargs
        assert {
            key: kwargs.get(key) for key in ("trace_id", "name", "value", "comment")
        } == {
            "trace_id": FEEDBACK["trace_id"],
            "name": "user_feedback",
            "value": FEEDBACK["rating"],
            "comment": FEEDBACK["comment"],
        }


@pytest.mark.usefixtures("serving_models")
def test_empty_violations(monkeypatch: pytest.MonkeyPatch) -> None:
    # Branch review criterion 7, M6a backend plan empty-violations finding.
    monkeypatch.setattr(extract, "load_violations", lambda *args, **kwargs: [])
    with pytest.raises(RuntimeError, match="(?i)violation"):
        api.build_pipeline()


@pytest.mark.parametrize("config", ["E8", "E9"])
def test_e8_e9_default(config: str) -> None:
    # Branch review criterion 8, evaluation.md §11.3 and the M6a plan E8 decision.
    baseline = E(
        config,
        FakeChat(lambda _: REFUSAL),
        FixedEmbedder(),
        [MOTORBIKE],
        graph={},
        reranker=FixedReranker(),
        records=RECORDS,
        corpus_ids=set(MOTORBIKE.provision_ids),
        tokenize=str.split,
    )
    assert baseline.pipeline.retrieve_with == "both"


@pytest.mark.parametrize("finish_reason", ["stop", "content_filter"])
@pytest.mark.usefixtures("azure_env", "fake_openai")
def test_stream_closing(finish_reason: str) -> None:
    # Branch review criterion 9, M6a plan step 4 SSE.
    first_piece = ANSWER[:20]
    chunks = (
        SimpleNamespace(
            choices=[
                SimpleNamespace(
                    delta=SimpleNamespace(content=text), finish_reason=reason
                )
            ],
            usage=None,
        )
        for text, reason in [(first_piece, None), (None, finish_reason)]
    )

    class SdkStream:
        def __init__(self) -> None:
            self.close = Mock()

        def __iter__(self) -> Self:
            return self

        def __next__(self) -> SimpleNamespace:
            return next(chunks)

        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_exc: object) -> None:
            self.close()

    sdk_stream = SdkStream()
    chat = AzureChat("gpt-test")
    (client,) = FakeAzureOpenAI.instances
    client.chat.completions.create = Mock(return_value=sdk_stream)
    tokens = chat.stream(MESSAGES)

    assert next(tokens) == first_piece
    if finish_reason == "content_filter":
        with pytest.raises(Exception):  # noqa: B017 - no exception type is specified
            list(tokens)
    else:
        tokens.close()
        sdk_stream.close.assert_called_once_with()
