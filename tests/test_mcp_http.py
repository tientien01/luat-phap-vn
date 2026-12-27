"""M9a step 3 acceptance: /mcp inside create_app (Streamable HTTP).

Source: docs/plans/completed/m9a-agent-mcp.md "Step 3 detail" (Interface,
`luatgt.api.main`; Tests: HTTP and Security), docs/product/agent.md 17.5,
US-11 AC3 (invalid Origin 403, per-IP rate limit, read-only).
"""

import json
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from mcp_support import (
    ANSWER_OK,
    AS_OF,
    CAR_LIGHT,
    LIGHT_ID,
    LIGHT_PID,
    AskPipeline,
    make_context,
)
from test_api import QUESTION, TODAY

from luatgt.api.main import Settings, create_app

OK_ORIGIN = "https://ok.example"
HEADERS = {
    "content-type": "application/json",
    "accept": "application/json, text/event-stream",
    "mcp-protocol-version": "2025-06-18",
}
LOOKUP = {"behaviors": [CAR_LIGHT.behavior_text], "as_of": AS_OF}


def settings(**kw: Any) -> Settings:
    base: dict[str, Any] = {
        "max_concurrent_asks": 1,
        "mcp_allowed_hosts": ("testserver",),
        "cors_origins": (OK_ORIGIN,),
    }
    return Settings(**{**base, **kw})


def make_app(
    pipeline: AskPipeline | None = None,
    clock: Callable[[], float] = lambda: 1_000_000.0,
    **kw: Any,
) -> Any:
    return create_app(
        pipeline=pipeline or AskPipeline(),
        today=lambda: TODAY,
        settings=settings(**kw),
        clock=clock,
        mcp_context=make_context(),
    )


def rpc(
    client: TestClient,
    method: str,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
) -> Any:
    return client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}},
        headers={**HEADERS, **(headers or {})},
    )


def tools_call(
    client: TestClient, name: str, args: dict[str, Any], **kw: Any
) -> dict[str, Any]:
    res = rpc(client, "tools/call", {"name": name, "arguments": args}, **kw)
    assert res.status_code == 200, res.text
    return res.json()["result"]


# --- settings -------------------------------------------------------------------


def test_settings_defaults_for_mcp() -> None:
    # Interface: mcp_rate_per_minute = 30; mcp_allowed_hosts = ().
    s = Settings()
    assert s.mcp_rate_per_minute == 30
    assert s.mcp_allowed_hosts == ()


def test_settings_read_the_mcp_environment_variables() -> None:
    # Interface: LUATGT_MCP_RATE_PER_MINUTE, LUATGT_MCP_ALLOWED_HOSTS (comma
    # list).
    s = Settings.from_env(
        {
            "LUATGT_MCP_RATE_PER_MINUTE": "5",
            "LUATGT_MCP_ALLOWED_HOSTS": "a.example, b.example",
        }
    )
    assert s.mcp_rate_per_minute == 5
    assert s.mcp_allowed_hosts == ("a.example", "b.example")


# --- mounting -------------------------------------------------------------------


def test_mcp_lists_the_seven_tools_inside_create_app() -> None:
    # Interface: /mcp is mounted when mcp_context is given.
    with TestClient(make_app()) as client:
        res = rpc(client, "tools/list")
    assert res.status_code == 200
    names = {t["name"] for t in res.json()["result"]["tools"]}
    assert names == {
        "resolve_date",
        "search_provisions",
        "lookup_violation",
        "compare_periods",
        "get_provision",
        "compute_total_fine",
        "verify_answer",
    }
    assert all(
        t["inputSchema"] and t["outputSchema"] for t in res.json()["result"]["tools"]
    )


def test_tool_call_returns_structured_content_and_text() -> None:
    with TestClient(make_app()) as client:
        result = tools_call(client, "lookup_violation", LOOKUP)
    assert result["isError"] is False
    assert result["structuredContent"]["status"] == "ok"
    assert result["structuredContent"]["provenance"]
    assert json.loads(result["content"][0]["text"]) == result["structuredContent"]


def test_verify_answer_over_http() -> None:
    with TestClient(make_app()) as client:
        result = tools_call(
            client,
            "verify_answer",
            {
                "answer": ANSWER_OK,
                "result_ids": [LIGHT_ID],
                "provision_ids": [LIGHT_PID],
                "as_of": AS_OF,
            },
        )
    assert result["structuredContent"]["data"]["ok"] is True


def test_mcp_is_404_without_context_or_env(monkeypatch: pytest.MonkeyPatch) -> None:
    # Interface: otherwise /mcp is 404 and nothing else changes.
    monkeypatch.delenv("LUATGT_MCP_DATABASE_URL", raising=False)
    app = create_app(pipeline=AskPipeline(), today=lambda: TODAY, settings=settings())
    with TestClient(app) as client:
        assert rpc(client, "tools/list").status_code == 404
        assert client.get("/mcp").status_code == 404
        assert client.get("/api/health").status_code == 200


def test_health_still_works_with_mcp_mounted() -> None:
    with TestClient(make_app()) as client:
        res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_ask_still_works_with_mcp_mounted() -> None:
    pipeline = AskPipeline()
    with TestClient(make_app(pipeline)) as client:
        res = client.post("/api/ask", json={"question": QUESTION})
    assert res.status_code == 200
    assert pipeline.calls == 1


# --- Origin and Host (US-11 AC3) ----------------------------------------------


def test_bad_origin_is_403() -> None:
    with TestClient(make_app()) as client:
        res = rpc(client, "tools/list", headers={"origin": "https://evil.example"})
    assert res.status_code == 403


def test_allowed_origin_is_served() -> None:
    with TestClient(make_app()) as client:
        res = rpc(client, "tools/list", headers={"origin": OK_ORIGIN})
    assert res.status_code == 200


def test_missing_origin_is_served() -> None:
    # agent.md 17.5: Origin check, missing -> allowed.
    with TestClient(make_app()) as client:
        res = rpc(client, "tools/list")
    assert res.status_code == 200


def test_foreign_host_is_421() -> None:
    with TestClient(make_app()) as client:
        res = rpc(client, "tools/list", headers={"host": "evil.example"})
    assert res.status_code == 421


def test_empty_allowed_hosts_means_localhost_only() -> None:
    # Interface: empty -> 127.0.0.1:*, localhost:*, [::1]:*.
    app = make_app(mcp_allowed_hosts=())
    with TestClient(app) as client:
        assert rpc(client, "tools/list").status_code == 421  # Host: testserver
        for host in ("localhost:8000", "127.0.0.1:8000", "[::1]:8000"):
            assert rpc(client, "tools/list", headers={"host": host}).status_code == 200


def test_rejected_requests_never_reach_a_tool() -> None:
    pipeline = AskPipeline()
    with TestClient(make_app(pipeline)) as client:
        bad = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "lookup_violation", "arguments": LOOKUP},
            },
            headers={**HEADERS, "origin": "https://evil.example"},
        )
    assert bad.status_code == 403
    assert "structuredContent" not in bad.text


# --- hostile input over HTTP --------------------------------------------------


def test_oversize_argument_is_an_error_result_not_a_crash() -> None:
    app = make_app()
    with TestClient(app, raise_server_exceptions=False) as client:
        result = tools_call(client, "resolve_date", {"question": "x" * 1_000_000})
    assert result["isError"] is True


def test_deeply_nested_body_is_not_a_server_error() -> None:
    depth = 50_000
    body = (
        '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":'
        '"lookup_violation","arguments":' + '{"a":' * depth + "1" + "}" * depth + "}}"
    )
    with TestClient(make_app(), raise_server_exceptions=False) as client:
        res = client.post("/mcp", content=body, headers=HEADERS)
        assert res.status_code < 500
        assert rpc(client, "tools/list").status_code == 200  # still serving


def test_unknown_tool_over_http_is_an_error_result() -> None:
    with TestClient(make_app()) as client:
        result = tools_call(client, "finish", {"type": "refusal", "text": "x"})
    assert result["isError"] is True


# --- rate limit (US-11 AC3) ---------------------------------------------------


def test_31st_request_in_a_minute_is_429_with_retry_after() -> None:
    # Interface: 30 per sliding minute per IP; 429 with Retry-After.
    with TestClient(make_app()) as client:
        codes = [rpc(client, "tools/list").status_code for _ in range(30)]
        assert codes == [200] * 30
        blocked = rpc(client, "tools/list")
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1


def test_rate_limit_follows_the_setting() -> None:
    with TestClient(make_app(mcp_rate_per_minute=2)) as client:
        codes = [rpc(client, "tools/list").status_code for _ in range(3)]
    assert codes == [200, 200, 429]


def test_rate_limit_window_slides() -> None:
    now = [1_000_000.0]
    with TestClient(make_app(clock=lambda: now[0], mcp_rate_per_minute=2)) as client:
        assert [rpc(client, "tools/list").status_code for _ in range(3)] == [
            200,
            200,
            429,
        ]
        now[0] += 61
        assert rpc(client, "tools/list").status_code == 200


def test_mcp_requests_do_not_spend_the_ask_quota() -> None:
    # Interface: separate from the /api/ask limits.
    with TestClient(make_app(rate_per_minute=1)) as client:
        for _ in range(31):
            rpc(client, "tools/list")
        res = client.post("/api/ask", json={"question": QUESTION})
    assert res.status_code == 200


def test_ask_requests_do_not_spend_the_mcp_quota() -> None:
    with TestClient(make_app(rate_per_minute=2, mcp_rate_per_minute=1)) as client:
        for _ in range(3):
            client.post("/api/ask", json={"question": QUESTION})
        res = rpc(client, "tools/list")
    assert res.status_code == 200


# --- busy slots shared with /api/ask ------------------------------------------


def test_busy_slot_gives_an_error_result_but_other_tools_work() -> None:
    # Interface: app.state.slots is the ask semaphore, shared with /mcp.
    app = make_app()
    with TestClient(app) as client:
        assert app.state.slots.acquire(blocking=False)
        busy = tools_call(client, "lookup_violation", LOOKUP)
        date_ok = tools_call(client, "resolve_date", {"question": "ngày 15/03/2021"})
        app.state.slots.release()
        free = tools_call(client, "lookup_violation", LOOKUP)
    assert busy["isError"] is True
    assert "busy" in busy["structuredContent"]["hint"].lower()
    assert "retry" in busy["structuredContent"]["hint"].lower()
    assert date_ok["isError"] is False
    assert free["isError"] is False


def test_mcp_call_releases_the_shared_slot() -> None:
    app = make_app()
    with TestClient(app) as client:
        tools_call(client, "lookup_violation", LOOKUP)
        assert app.state.slots.acquire(blocking=False)
