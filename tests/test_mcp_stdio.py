"""M9a step 3 acceptance: stdio round trip and the read-only reader pool.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 3 detail" (Interface,
`luatgt.mcp.stdio.serve`, `luatgt.db.store.open_reader`; Tests: stdio and
Security), US-11 AC3 (read-only).
"""

import os
import sys
from pathlib import Path

import pytest
from mcp import Client, StdioServerParameters
from mcp_support import AS_OF, CAR_LIGHT, LIGHT_PID

pytestmark = pytest.mark.anyio

HELPER = Path(__file__).with_name("mcp_stdio_helper.py")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


async def test_stdio_round_trip_initialize_list_and_call() -> None:
    # Interface: serve(ctx) serves build_server(ctx) over stdin/stdout until
    # EOF; plan Tests: initialize, tools/list, one call.
    params = StdioServerParameters(
        command=sys.executable,
        args=[str(HELPER)],
        env={**os.environ},
        cwd=HELPER.parent.parent,
    )
    async with Client(params) as client:
        listed = await client.list_tools()
        assert {t.name for t in listed.tools} == {
            "resolve_date",
            "search_provisions",
            "lookup_violation",
            "compare_periods",
            "get_provision",
            "compute_total_fine",
            "verify_answer",
        }
        res = await client.call_tool(
            "lookup_violation",
            {"behaviors": [CAR_LIGHT.behavior_text], "as_of": AS_OF},
        )
        assert not res.is_error
        assert res.structured_content is not None
        assert res.structured_content["status"] == "ok"
        assert res.structured_content["provenance"][0]["provision_id"] == LIGHT_PID
        bad = await client.call_tool("finish", {"type": "refusal", "text": "x"})
        assert bad.is_error


def test_reader_pool_refuses_writes() -> None:
    # Interface: open_reader(url) -> ConnectionPool; every connection refuses
    # writes (default_transaction_read_only).
    url = os.environ.get("LUATGT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set LUATGT_TEST_DATABASE_URL to run against Postgres")
    import psycopg

    from luatgt.db.store import open_reader

    pool = open_reader(url)
    try:
        with pool.connection() as conn:
            row = conn.execute("SHOW default_transaction_read_only").fetchone()
            assert row is not None
            assert row[0] == "on"
        with pytest.raises(psycopg.Error), pool.connection() as conn:
            conn.execute("CREATE TEMP TABLE mcp_write_probe (x int)")
    finally:
        pool.close()
