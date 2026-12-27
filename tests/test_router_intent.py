"""Acceptance tests for the M9a step 5 router: the `multi_violation` intent and
`Pipeline.answer(query=)`.

Source: SPEC §17.2 (docs/product/agent.md: two intents route to the agent, no
extra LLM call), §11.6 router row (docs/product/evaluation.md) and "Step 5
detail" of docs/plans/completed/m9a-agent-mcp.md (Design: Router).
"""

import json
from datetime import date
from typing import cast

import pytest
from test_m7_step1 import Search

from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Pipeline
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval import query_understanding as qu
from luatgt.retrieval.hybrid import Bm25, Dense
from luatgt.retrieval.query_understanding import Query

CURRENT = date(2025, 6, 1)
EARLIEST = date(2020, 1, 1)
COMPARE = "Mức phạt hiện nay và trước đây đối với vượt đèn đỏ thay đổi như thế nào?"
MULTI = "Vượt đèn đỏ và chạy quá tốc độ bị phạt tổng cộng bao nhiêu?"
DOC = "100/2019/NĐ-CP"
NEW = "168/2024/NĐ-CP"


# --- contract 1: intents, prompt ----------------------------------------------


def test_multi_violation_is_an_intent() -> None:
    # Source: §17.2 (new intent `multi_violation`); step 5 design, Router.
    assert "multi_violation" in qu.INTENTS
    assert "compare_over_time" in qu.INTENTS  # the existing intent stays


def test_routed_intents_are_the_two_that_go_to_the_agent() -> None:
    # Source: §17.2 ("questions with it or with the existing compare_over_time").
    assert frozenset({"multi_violation", "compare_over_time"}) == qu.ROUTED
    assert isinstance(qu.ROUTED, frozenset)


def test_prompt_version_is_qu_v2() -> None:
    # Source: step 5 design, Router ("prompt `qu-v2`").
    assert qu.PROMPT_VERSION == "qu-v2"


def test_system_prompt_names_the_new_intent() -> None:
    # Source: step 5 design, Router; the model can only return what it is told.
    assert "multi_violation" in qu.SYSTEM


def test_parse_keeps_multi_violation() -> None:
    # Source: §17.2; today parse() turns an unknown intent into rule_question.
    reply = json.dumps(
        {
            "intent": "multi_violation",
            "vehicle_type": "car",
            "rewritten_query": "tổng mức phạt",
        }
    )

    query = qu.parse(reply, MULTI)

    assert query == Query("multi_violation", "car", "tổng mức phạt")


def test_parse_still_falls_back_for_unknown_intents() -> None:
    # Source: step 5 design ("v2 behaviour changes only through the prompt").
    assert qu.parse('{"intent": "chat"}', MULTI).intent == "rule_question"


# --- contract 2: Pipeline.answer(query=) --------------------------------------


def _pipeline(intent: str = "rule_question", **kwargs: object) -> Pipeline:
    chunks = [
        Chunk("old", "Quy định cũ", DOC, (f"{DOC}#D1",), EARLIEST, date(2025, 1, 1)),
        Chunk("new", "Quy định mới", NEW, (f"{NEW}#D1",), date(2025, 1, 1), None),
    ]
    understanding = json.dumps({"intent": intent, "rewritten_query": COMPARE})
    return Pipeline(
        chat=FakeChat(lambda _: REFUSAL),
        chunks=chunks,
        dense=cast(Dense, Search([0, 1])),
        bm25=cast("Bm25 | None", None),
        understand_chat=FakeChat(lambda _: understanding),
        temporal=True,
        **{"earliest": EARLIEST, **kwargs},  # type: ignore[arg-type]
    )


def test_answer_without_query_understands_once() -> None:
    # Source: step 5 design ("omitted, the code path is the same as today").
    pipeline = _pipeline()
    chat = cast(FakeChat, pipeline.understand_chat)

    result = pipeline.answer(COMPARE, CURRENT)

    assert len(chat.calls) == 1
    assert result.query is not None
    assert result.query.intent == "rule_question"


def test_answer_with_a_query_skips_understanding() -> None:
    # Source: §17.2 "No extra LLM call"; step 5 design (`query=` skips understand()).
    pipeline = _pipeline()
    chat = cast(FakeChat, pipeline.understand_chat)
    query = Query("rule_question", None, COMPARE)

    result = pipeline.answer(COMPARE, CURRENT, query=query)

    assert chat.calls == []
    assert result.query == query


def test_the_given_query_drives_the_pipeline() -> None:
    # Source: step 5 design; the compare intent in `query` (not in the chat reply)
    # must widen the period, as it does for an understood question (E11).
    pipeline = _pipeline("rule_question", compare_period=True)
    query = Query("compare_over_time", None, COMPARE)

    result = pipeline.answer(COMPARE, CURRENT, query=query)

    assert result.period == (EARLIEST, CURRENT)
    assert result.query is not None
    assert result.query.intent == "compare_over_time"


@pytest.mark.parametrize("hook", ["on_token", "on_retry"])
def test_answer_accepts_stream_hooks_with_query(hook: str) -> None:
    # Source: step 5 design; the API passes hooks and query together.
    pipeline = _pipeline()
    chat = cast(FakeChat, pipeline.understand_chat)
    query = Query("rule_question", None, COMPARE)

    pipeline.answer(COMPARE, CURRENT, None, **{hook: lambda *_: None}, query=query)

    assert chat.calls == []
