"""Langfuse traces carry the pipeline's evidence and stage timings, so a live
answer can be debugged from its trace (why it refused, which chunks it used,
which stage was slow)."""

from __future__ import annotations

import json
import sys
import types
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from typing import Any

import pytest
from fastapi.testclient import TestClient
from test_api import CHUNK, GENERATED, QUESTION, TODAY, FakePipeline
from test_m6a_step1 import Search, _pipeline

from luatgt.api import main as api
from luatgt.api import tracing
from luatgt.generation.generate import Generated
from luatgt.llm import FakeChat


class FakeTracer:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def record(self, **kwargs: Any) -> None:
        self.calls.append(kwargs)

    def score(self, **kwargs: Any) -> None:
        pass


class Reranker:
    name = "fake-reranker"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [0.9 - i / 10 for i in range(len(texts))]


@pytest.fixture(autouse=True)
def no_langfuse_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)


def test_answer_times_each_stage() -> None:
    pipeline = _pipeline(Search({QUESTION: [0, 1, 2]}), reranker=Reranker())
    pipeline.corpus_ids = {c.provision_ids[0] for c in pipeline.chunks}
    gen = pipeline.answer(QUESTION, date(2025, 1, 1))
    assert {"understand", "retrieve", "rerank", "generate", "verify"} <= set(
        gen.timings
    )
    assert all(isinstance(s, float) and s >= 0 for s in gen.timings.values())


def test_early_refusal_keeps_its_timings() -> None:
    pipeline = _pipeline(Search({}))
    pipeline.understand_chat = FakeChat(
        lambda _: json.dumps({"intent": "out_of_scope", "rewritten_query": "x"})
    )
    gen = pipeline.answer(QUESTION, date(2025, 1, 1))
    assert gen.refusal == "out_of_scope"
    assert set(gen.timings) == {"understand"}


def _ask(gen: Generated, *, stream: bool = False) -> dict[str, Any]:
    class Pipeline(FakePipeline):
        def answer(
            self,
            question: str,
            current: date,
            as_of: date | None = None,
            on_token: Callable[[str], None] | None = None,
            on_retry: Callable[[], None] | None = None,
        ) -> Generated:
            if on_token:
                on_token(gen.text)
            return super().answer(question, current, as_of)

    tracer = FakeTracer()
    app = api.create_app(pipeline=Pipeline(gen), today=lambda: TODAY, tracer=tracer)
    with TestClient(app) as client:
        r = client.post("/api/ask", json={"question": QUESTION, "stream": stream})
    assert r.status_code == 200
    [call] = tracer.calls
    return call


@pytest.mark.parametrize("stream", [False, True])
def test_trace_holds_pipeline_evidence(stream: bool) -> None:
    gen = replace(
        GENERATED,
        period=(date(2025, 3, 1), date(2025, 3, 31)),
        top_score=0.91,
        confidence="low",
        problems=("con số không có trong nguồn: 5,000,000 đồng",),
        retries=1,
        timings={"retrieve": 0.2, "generate": 1.5},
    )
    call = _ask(gen, stream=stream)
    assert call["timings"] == {"retrieve": 0.2, "generate": 1.5}
    assert isinstance(call["latency_s"], float)
    assert call["period"] == ["2025-03-01", "2025-03-31"]
    assert call["intent"] == "fine_lookup"
    assert call["rewritten_query"] == QUESTION
    assert call["top_score"] == 0.91
    assert call["retries"] == 1
    assert call["problems"] == list(gen.problems)
    assert call["context_ids"] == [CHUNK.id]
    assert call["ranked_ids"] == [CHUNK.id]
    assert set(call["tags"]) == {"confidence:low", "retried"}
    json.dumps({k: v for k, v in call.items() if k != "response"})  # serializable


@pytest.mark.parametrize(
    ("gen", "tag"),
    [
        (replace(GENERATED, refusal="low_score", top_score=0.2), "refusal:low_score"),
        (replace(GENERATED, text="KHÔNG TÌM THẤY QUY ĐỊNH"), "refusal:model"),
    ],
)
def test_refusals_are_tagged(gen: Generated, tag: str) -> None:
    assert tag in _ask(gen)["tags"]


def test_plain_answer_has_no_tags() -> None:
    assert _ask(GENERATED)["tags"] == []


def test_langfuse_tracer_sends_metadata_and_tags(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: dict[str, Any] = {}

    class Observation:
        def end(self) -> None:
            seen["ended"] = True

    class Client:
        def __init__(self, **_: Any) -> None:
            pass

        def start_observation(self, **kw: Any) -> Observation:
            seen["observation"] = kw
            return Observation()

    class Propagate:
        def __init__(self, **kw: Any) -> None:
            seen["propagated"] = kw

        def __enter__(self) -> None:
            pass

        def __exit__(self, *_: object) -> None:
            pass

    fake = types.SimpleNamespace(Langfuse=Client, propagate_attributes=Propagate)
    monkeypatch.setitem(sys.modules, "langfuse", fake)
    tracer = tracing.make_tracer(
        {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"}
    )
    tracer.record(
        trace_id="t",
        question=QUESTION,
        as_of=None,
        response={"answer": "a"},
        top_score=0.9,
        tags=["retried"],
    )
    obs = seen["observation"]
    assert obs["output"] == {"answer": "a"}
    assert obs["metadata"] == {"top_score": 0.9}
    assert seen["propagated"] == {"tags": ["retried"]}
    assert seen["ended"]
