"""M9a step 3 acceptance: MCP contract tests over the in-memory client.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 3 detail" (Interface,
`luatgt.mcp.server`; Tests: Contract and Security), docs/product/agent.md
17.3 and 17.5, docs/product/user-stories.md US-11 AC1 and AC2.
"""

import json
import threading
from typing import Any

import jsonschema
import pytest
from mcp import Client
from mcp_support import (
    ANSWER_OK,
    AS_OF,
    CAR_LIGHT,
    LIGHT_ID,
    LIGHT_PID,
    SPEED_ID,
    UNKNOWN_RESULT_ID,
    make_context,
)

from luatgt.agent.envelope import Envelope
from luatgt.agent.tools import PUBLIC_TOOLS, call
from luatgt.mcp.server import INSTRUCTIONS, build_server

pytestmark = pytest.mark.anyio

NAMES = {
    "resolve_date",
    "search_provisions",
    "lookup_violation",
    "compare_periods",
    "get_provision",
    "compute_total_fine",
    "verify_answer",
}
LOOKUP = {"behaviors": [CAR_LIGHT.behavior_text], "as_of": AS_OF}


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def call_tool(
    name: str, args: dict[str, Any], **server_kw: Any
) -> tuple[bool, dict[str, Any] | None, str]:
    server = build_server(server_kw.pop("context", None) or make_context(), **server_kw)
    async with Client(server) as client:
        res = await client.call_tool(name, args)
    text = "".join(getattr(block, "text", "") for block in res.content)
    return res.is_error, res.structured_content, text


# --- tools/list (US-11 AC1) ---------------------------------------------------


async def test_lists_exactly_the_seven_tools_without_finish() -> None:
    # US-11 AC1; agent.md 17.5 ("finish is not exposed").
    async with Client(build_server(make_context())) as client:
        listed = await client.list_tools()
    assert {t.name for t in listed.tools} == NAMES
    assert len(listed.tools) == 7


async def test_every_tool_declares_input_and_output_schema() -> None:
    # US-11 AC1; Interface: input_schema = args model schema, output_schema =
    # Envelope schema, description = the function docstring.
    async with Client(build_server(make_context())) as client:
        listed = await client.list_tools()
    for tool in listed.tools:
        model, fn = PUBLIC_TOOLS[tool.name]
        assert tool.input_schema == model.model_json_schema()
        assert tool.output_schema == Envelope.model_json_schema()
        assert tool.description
        assert " ".join(tool.description.split()) == " ".join(
            (fn.__doc__ or "").split()
        )


async def test_context_can_be_a_factory() -> None:
    # Interface: build_server(context: ToolContext | Callable[[], ToolContext]).
    ok, structured, _ = await call_tool(
        "lookup_violation", LOOKUP, context=make_context
    )
    assert not ok
    assert structured is not None
    assert structured["status"] == "ok"


def test_instructions_tell_clients_to_cite_and_verify() -> None:
    # Interface: INSTRUCTIONS: cite only tool results; call verify_answer
    # before answering (agent.md 17.5).
    assert "verify_answer" in INSTRUCTIONS
    assert "cite" in INSTRUCTIONS.lower()


# --- result shapes (US-11 AC2) ------------------------------------------------


async def test_ok_result_has_provenance_and_is_not_an_error() -> None:
    # US-11 AC2: provenance = document, path, validity interval.
    is_error, structured, _ = await call_tool("lookup_violation", LOOKUP)
    assert not is_error
    assert structured is not None
    assert structured["status"] == "ok"
    prov = structured["provenance"]
    assert prov
    assert prov[0]["document_id"] == "168/2024/NĐ-CP"
    assert prov[0]["provision_id"] == LIGHT_PID
    assert prov[0]["citation"]
    assert prov[0]["valid_from"] == "2025-01-01"
    assert prov[0]["valid_to"] is None
    assert prov[0]["source_url"] == "https://example.test/168"


async def test_not_found_is_a_normal_result_not_an_error() -> None:
    # Design: a miss is data, not a failure; US-11 AC2: never a near match.
    is_error, structured, _ = await call_tool(
        "lookup_violation", {"behaviors": ["zzz"], "as_of": AS_OF}
    )
    assert not is_error
    assert structured is not None
    assert structured["status"] == "not_found"
    assert structured["hint"]
    assert structured["provenance"] == []


async def test_error_result_sets_is_error_with_a_hint() -> None:
    is_error, structured, _ = await call_tool(
        "lookup_violation", {**LOOKUP, "color": "red"}
    )
    assert is_error
    assert structured is not None
    assert structured["status"] == "error"
    assert "color" in structured["hint"]


@pytest.mark.parametrize(
    ("name", "args", "status"),
    [
        ("resolve_date", {"question": "Vượt đèn đỏ ngày 15/03/2021"}, "ok"),
        ("search_provisions", {"query": "đèn tín hiệu", "as_of": AS_OF}, "ok"),
        (
            "search_provisions",
            {"query": "không có kết quả", "as_of": AS_OF},
            "not_found",
        ),
        ("lookup_violation", LOOKUP, "ok"),
        ("get_provision", {"ref": LIGHT_PID, "as_of": AS_OF}, "ok"),
        ("get_provision", {"ref": "168/2024/NĐ-CP#D99", "as_of": AS_OF}, "not_found"),
        (
            "compute_total_fine",
            {"result_ids": [LIGHT_ID, SPEED_ID], "as_of": AS_OF},
            "ok",
        ),
        (
            "compute_total_fine",
            {"result_ids": [UNKNOWN_RESULT_ID], "as_of": AS_OF},
            "not_found",
        ),
        (
            "verify_answer",
            {
                "answer": ANSWER_OK,
                "result_ids": [LIGHT_ID],
                "provision_ids": [LIGHT_PID],
                "as_of": AS_OF,
            },
            "ok",
        ),
    ],
)
async def test_each_tool_answers_with_the_envelope_status(
    name: str, args: dict[str, Any], status: str
) -> None:
    # Interface: tools/call goes through call(..., PUBLIC_TOOLS); is_error is
    # true only for status "error".
    is_error, structured, _ = await call_tool(name, args)
    assert not is_error
    assert structured is not None
    assert structured["status"] == status


async def test_compute_total_fine_error_is_is_error() -> None:
    is_error, structured, _ = await call_tool(
        "compute_total_fine", {"result_ids": [LIGHT_ID, LIGHT_ID], "as_of": AS_OF}
    )
    assert is_error
    assert structured is not None
    assert structured["status"] == "error"


async def test_verify_answer_reports_a_failed_check_as_data() -> None:
    # A wrong amount is ok=false inside a normal result, not isError.
    is_error, structured, _ = await call_tool(
        "verify_answer",
        {"answer": ANSWER_OK.replace("800.000", "700.000"), "result_ids": [LIGHT_ID],
         "provision_ids": [LIGHT_PID], "as_of": AS_OF},
    )  # fmt: skip
    assert not is_error
    assert structured is not None
    assert structured["data"]["ok"] is False
    assert structured["data"]["problems"]


# --- structured content and text content --------------------------------------


@pytest.mark.parametrize(
    "args", [LOOKUP, {**LOOKUP, "color": "red"}, {"behaviors": ["zzz"], "as_of": AS_OF}]
)
async def test_text_content_is_the_same_json_as_structured_content(
    args: dict[str, Any],
) -> None:
    # Interface: content = one text block with the same JSON.
    server = build_server(make_context())
    async with Client(server) as client:
        res = await client.call_tool("lookup_violation", args)
    assert len(res.content) == 1
    assert res.content[0].type == "text"
    assert json.loads(res.content[0].text) == res.structured_content
    expected = res.structured_content
    assert expected is not None
    assert Envelope.model_validate(expected).model_dump(mode="json") == expected


async def test_structured_content_validates_against_output_schema() -> None:
    # Contract: structured_content validates against output_schema.
    async with Client(build_server(make_context())) as client:
        listed = await client.list_tools()
        schemas = {t.name: t.output_schema for t in listed.tools}
        for name, args in [
            ("lookup_violation", LOOKUP),
            ("lookup_violation", {**LOOKUP, "color": "red"}),
            ("get_provision", {"ref": LIGHT_PID, "as_of": AS_OF}),
        ]:
            res = await client.call_tool(name, args)
            jsonschema.validate(res.structured_content, schemas[name])


# --- invalid and hostile arguments --------------------------------------------


@pytest.mark.parametrize(
    ("name", "args", "field"),
    [
        ("resolve_date", {"question": "x" * 2001}, "question"),
        ("search_provisions", {"query": "x" * 501, "as_of": AS_OF}, "query"),
        ("search_provisions", {"query": "đèn", "as_of": AS_OF, "limit": 21}, "limit"),
        ("lookup_violation", {**LOOKUP, "limit": 21}, "limit"),
        ("lookup_violation", {**LOOKUP, "behaviors": "một chuỗi"}, "behaviors"),
        ("lookup_violation", {**LOOKUP, "behaviors": ["a"] * 5}, "behaviors"),
        ("lookup_violation", {**LOOKUP, "as_of": 20250601}, "as_of"),
        ("lookup_violation", {**LOOKUP, "extra": 1}, "extra"),
        ("get_provision", {"ref": "x" * 201, "as_of": AS_OF}, "ref"),
        (
            "compute_total_fine",
            {"result_ids": [LIGHT_ID] * 11, "as_of": AS_OF},
            "result_ids",
        ),
        ("verify_answer", {"answer": "x" * 4001, "as_of": AS_OF}, "answer"),
        (
            "verify_answer",
            {"answer": "x", "as_of": AS_OF, "result_ids": None},
            "result_ids",
        ),
    ],
)
async def test_invalid_arguments_are_an_error_result_with_a_hint(
    name: str, args: dict[str, Any], field: str
) -> None:
    # Contract: invalid args (extra field, oversize string, limit > 20, bad
    # JSON types) -> is_error with a hint.
    is_error, _, text = await call_tool(name, args)
    assert is_error
    assert field in text


def test_deeply_nested_json_is_an_error_envelope() -> None:
    # Security (plan Tests): deep JSON. The in-memory client cannot send it,
    # so go through the call path the server uses.
    depth = 100_000
    deep = '{"a":' * depth + "1" + "}" * depth
    env = call(make_context(), "lookup_violation", deep, tools=PUBLIC_TOOLS)
    assert env.status == "error"
    assert env.hint


async def test_server_keeps_working_after_a_bad_call() -> None:
    async with Client(build_server(make_context())) as client:
        res = await client.call_tool("lookup_violation", {})
        assert res.is_error
        again = await client.call_tool("lookup_violation", LOOKUP)
        assert not again.is_error


@pytest.mark.parametrize("name", ["finish", "delete_everything"])
async def test_unknown_tool_including_finish_is_an_error_listing_tools(
    name: str,
) -> None:
    # Interface: unknown tool (finish included) -> is_error with a hint
    # listing the tools.
    is_error, structured, text = await call_tool(name, {"type": "refusal", "text": "x"})
    assert is_error
    for tool in NAMES:
        assert tool in text
    if structured is not None:
        assert structured["status"] == "error"
        assert structured["hint"]


async def test_backend_failure_does_not_leak_to_the_client() -> None:
    # OWASP MCP list in plan 3e: no stack traces to clients.
    def boom(*_: Any) -> Any:
        raise RuntimeError("secret-db-password")

    ctx = make_context(match=boom)
    is_error, _, text = await call_tool("lookup_violation", LOOKUP, context=ctx)
    assert is_error
    assert "secret-db-password" not in text
    assert "Traceback" not in text


# --- busy slots (agent.md 17.5, Q2 A) -----------------------------------------


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("lookup_violation", LOOKUP),
        ("search_provisions", {"query": "đèn tín hiệu", "as_of": AS_OF}),
        ("compare_periods", {"behavior": CAR_LIGHT.behavior_text}),
    ],
)
async def test_busy_slots_return_an_error_with_a_retry_hint(
    name: str, args: dict[str, Any]
) -> None:
    # Interface: none free -> is_error, hint says "busy" and "retry".
    slots = threading.Semaphore(1)
    assert slots.acquire(blocking=False)
    is_error, structured, text = await call_tool(name, args, slots=slots)
    assert is_error
    assert structured is not None
    assert structured["status"] == "error"
    assert "busy" in structured["hint"].lower()
    assert "retry" in structured["hint"].lower()
    assert "busy" in text.lower()


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("resolve_date", {"question": "đèn đỏ ngày 15/03/2021"}),
        ("get_provision", {"ref": LIGHT_PID, "as_of": AS_OF}),
        ("compute_total_fine", {"result_ids": [LIGHT_ID], "as_of": AS_OF}),
    ],
)
async def test_other_tools_work_while_slots_are_busy(
    name: str, args: dict[str, Any]
) -> None:
    # Interface: only the reranker tools (HEAVY) take a slot.
    slots = threading.Semaphore(1)
    assert slots.acquire(blocking=False)
    is_error, structured, _ = await call_tool(name, args, slots=slots)
    assert not is_error
    assert structured is not None
    assert structured["status"] == "ok"


async def test_slot_is_released_after_each_call() -> None:
    # Interface: takes a slot with acquire(blocking=False) and releases it.
    slots = threading.Semaphore(1)
    server = build_server(make_context(), slots=slots)
    async with Client(server) as client:
        for _ in range(3):
            res = await client.call_tool("lookup_violation", LOOKUP)
            assert not res.is_error
        bad = await client.call_tool("lookup_violation", {**LOOKUP, "limit": 99})
        assert bad.is_error
    assert slots.acquire(blocking=False)


async def test_slot_is_released_when_the_backend_fails() -> None:
    def boom(*_: Any) -> Any:
        raise RuntimeError("down")

    slots = threading.Semaphore(1)
    server = build_server(make_context(match=boom), slots=slots)
    async with Client(server) as client:
        res = await client.call_tool("lookup_violation", LOOKUP)
        assert res.is_error
    assert slots.acquire(blocking=False)
