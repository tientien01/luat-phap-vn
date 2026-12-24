"""Regression tests for the review findings on the MCP server (step 3e).

Source: the review card R1-R7 (plan m9a-agent-mcp.md "Step 3 detail", SPEC
17.5). Each test names the finding it covers.
"""

import logging
import re
import threading
import time
from typing import Any

import anyio
import pytest
from fastapi.testclient import TestClient
from mcp import Client
from mcp_support import (
    AS_OF,
    CAR_LIGHT,
    D168,
    LIGHT_PID,
    AskPipeline,
    fake_history,
    fake_match,
    make_context,
    violation,
)
from test_api import TODAY

from luatgt.agent.tools import PUBLIC_TOOLS, call
from luatgt.api.main import Settings, create_app
from luatgt.db import schema
from luatgt.db.store import open_reader
from luatgt.mcp.server import build_server

LOOKUP = {"behaviors": [CAR_LIGHT.behavior_text], "as_of": AS_OF}
SIX = {
    "resolve_date",
    "search_provisions",
    "lookup_violation",
    "get_provision",
    "compute_total_fine",
    "verify_answer",
}


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


# --- R1: tool calls run off the event loop --------------------------------------


@pytest.mark.anyio
async def test_r1_slow_tool_does_not_block_other_calls() -> None:
    entered, release = threading.Event(), threading.Event()

    def slow_match(text: str, records: Any, limit: int) -> Any:
        entered.set()
        release.wait(10)
        return fake_match(text, records, limit)

    # a regression blocks the event loop, so a watchdog thread frees it
    watchdog = threading.Timer(3, release.set)
    watchdog.start()
    answered_while_blocked = False
    try:
        async with (
            Client(build_server(make_context(match=slow_match))) as client,
            anyio.create_task_group() as tg,
        ):

            async def lookup() -> None:
                await client.call_tool("lookup_violation", LOOKUP)

            tg.start_soon(lookup)
            while not entered.is_set():
                await anyio.sleep(0.01)
            with anyio.fail_after(5):
                res = await client.call_tool(
                    "resolve_date", {"question": "ngày 15/03/2021"}
                )
            answered_while_blocked = not release.is_set()
            assert not res.is_error
            release.set()
    finally:
        release.set()
        watchdog.cancel()
    assert answered_while_blocked


# --- R2: warming up -------------------------------------------------------------


@pytest.mark.anyio
async def test_r2_context_still_loading_is_a_retry_error() -> None:
    async with Client(build_server(lambda: None)) as client:  # type: ignore[arg-type,return-value]
        listed = await client.list_tools()
        assert {t.name for t in listed.tools} == SIX
        for name, args in [
            ("resolve_date", {"question": "ngày 15/03/2021"}),
            ("lookup_violation", LOOKUP),
            ("verify_answer", {"answer": "x", "as_of": AS_OF}),
        ]:
            res = await client.call_tool(name, args)
            assert res.is_error
            assert res.structured_content is not None
            hint = res.structured_content["hint"].lower()
            assert "warming up" in hint
            assert "retry" in hint


# --- R3: the reader pool fails fast ---------------------------------------------


def test_r3_open_reader_fails_fast_on_unreachable_database() -> None:
    start = time.monotonic()
    with pytest.raises(Exception) as caught:
        open_reader("postgresql://u:p@127.0.0.1:1/x", max_size=4, timeout=2)  # type: ignore[call-arg]
    assert not isinstance(caught.value, TypeError)
    assert time.monotonic() - start < 10


# --- R4: verify_answer bounds the lookups ---------------------------------------


def test_r4_many_unknown_citations_cost_bounded_history_calls() -> None:
    calls: list[str] = []

    def counting(pid: str) -> Any:
        calls.append(pid)
        return fake_history(pid)

    ids = [f"{D168}#D{n}.K1.a" for n in range(100, 200)]
    answer = "Theo " + ", ".join(f"[{i}]" for i in ids) + "."
    ctx = make_context(history=counting)
    env = call(
        ctx,
        "verify_answer",
        {"answer": answer, "provision_ids": [LIGHT_PID], "as_of": AS_OF},
        tools=PUBLIC_TOOLS,
    )
    assert env.status == "ok"
    assert len(calls) <= 30 + 1  # citation check + one per given provision id
    assert env.data["ok"] is False
    assert env.data["problems"]


# --- R5: source_ids citations ---------------------------------------------------


def test_r5_citing_a_source_provision_of_the_record_is_accepted() -> None:
    source = f"{D168}#D6.K9.d"
    record = violation(
        f"{D168}#D6.K9.c",
        behavior_text="Điều khiển xe có nồng độ cồn",
        fine_min=None,
        fine_max=None,
        suspension_min_months=22,
        suspension_max_months=22,
        source_ids=(f"{D168}#D6.K9.c", source),
    )
    ctx = make_context(
        records=(record,),
        corpus_ids={record.provision_id, source},
        history=lambda _: None,
    )
    rid = f"viol:{record.provision_id}@2025-01-01:car"
    answer = f"Tước quyền sử dụng giấy phép lái xe 22 tháng theo [{source}]."
    env = call(
        ctx,
        "verify_answer",
        {"answer": answer, "result_ids": [rid], "as_of": AS_OF},
        tools=PUBLIC_TOOLS,
    )
    assert env.status == "ok"
    assert env.data["unresolved"] == []
    assert env.data["ok"] is True, env.data["problems"]


# --- R6: reader role grants -----------------------------------------------------


def test_r6_reader_role_grants_select_on_content_tables_only() -> None:
    sql = schema.READER_ROLE_SQL
    assert "all tables" not in sql.lower()
    assert "feedback" not in sql.lower()
    assert "ask_days" not in sql.lower()
    for table in schema.CONTENT:
        assert re.search(rf"\b{table}\b", sql), table
    assert "select" in sql.lower()
    assert not re.search(r"\b(insert|update|delete)\b", sql, re.IGNORECASE)


# --- R7: warn when only localhost is served -------------------------------------


def test_r7_empty_allowed_hosts_logs_a_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING):
        app = create_app(
            pipeline=AskPipeline(),
            today=lambda: TODAY,
            settings=Settings(mcp_allowed_hosts=()),
            mcp_context=make_context(),
        )
        with TestClient(app):
            pass
    warned = [
        r
        for r in caplog.records
        if r.levelno == logging.WARNING and "LUATGT_MCP_ALLOWED_HOSTS" in r.getMessage()
    ]
    assert warned


def test_r7_configured_hosts_log_no_such_warning(
    caplog: pytest.LogCaptureFixture,
) -> None:
    with caplog.at_level(logging.WARNING):
        app = create_app(
            pipeline=AskPipeline(),
            today=lambda: TODAY,
            settings=Settings(mcp_allowed_hosts=("api.example",)),
            mcp_context=make_context(),
        )
        with TestClient(app):
            pass
    assert not [
        r for r in caplog.records if "LUATGT_MCP_ALLOWED_HOSTS" in r.getMessage()
    ]
