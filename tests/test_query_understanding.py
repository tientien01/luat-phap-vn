"""Acceptance tests for M5 step 3 query understanding."""

import json

from luatgt.llm import FakeChat

# isort: split
from luatgt.retrieval.query_understanding import Query, messages, parse, understand

QUESTION = "Xe máy vượt đèn đỏ bị phạt bao nhiêu?"
REWRITTEN_QUERY = (
    "Mức phạt xe máy không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
)
MODEL_REPLY = json.dumps(
    {
        "intent": "fine_lookup",
        "vehicle_type": "motorbike",
        "rewritten_query": REWRITTEN_QUERY,
    },
    ensure_ascii=False,
)


def test_parse_reads_plain_and_fenced_json() -> None:
    # SPEC §7.2 step 1; M5 plan step 3; task card criterion 1.
    expected = Query("fine_lookup", "motorbike", REWRITTEN_QUERY)
    for reply in (MODEL_REPLY, f"```json\n{MODEL_REPLY}\n```"):
        assert parse(reply, QUESTION) == expected, reply


def test_parse_keeps_question_in_scope_when_intent_is_invalid() -> None:
    # SPEC §7.3 and US-05 AC1–AC2; M5 plan step 3; task card criterion 2.
    other_fields = {"vehicle_type": "motorbike", "rewritten_query": REWRITTEN_QUERY}
    for reply in (
        json.dumps({"intent": "unknown", **other_fields}),
        json.dumps(other_fields),
        "Xe máy không chấp hành đèn tín hiệu giao thông.",
    ):
        assert parse(reply, QUESTION) == Query("rule_question", None, QUESTION), reply


def test_parse_defaults_unknown_vehicle_and_empty_rewrite() -> None:
    # SPEC §7.2 step 1; M5 plan step 3; task card criterion 3.
    unknown_vehicle = json.dumps(
        {
            "intent": "fine_lookup",
            "vehicle_type": "truck",
            "rewritten_query": REWRITTEN_QUERY,
        }
    )
    empty_rewrite = json.dumps(
        {"intent": "fine_lookup", "vehicle_type": "motorbike", "rewritten_query": ""}
    )

    expected = Query("fine_lookup", None, REWRITTEN_QUERY)
    assert parse(unknown_vehicle, QUESTION) == expected
    assert parse(empty_rewrite, QUESTION) == Query("fine_lookup", "motorbike", QUESTION)


def test_understand_calls_chat_once_with_question_messages() -> None:
    # SPEC §7.2 step 1; M5 plan step 3; task card criterion 4.
    chat = FakeChat(lambda _: MODEL_REPLY)

    result = understand(chat, QUESTION)

    assert chat.calls == [messages(QUESTION)]
    system_message, user_message = chat.calls[0]
    assert system_message["role"] == "system"
    assert user_message["role"] == "user"
    assert QUESTION in user_message["content"]
    assert result == Query("fine_lookup", "motorbike", REWRITTEN_QUERY)
