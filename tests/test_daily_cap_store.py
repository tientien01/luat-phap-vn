"""A4 review fix: the global cap lives in Postgres, so scale-to-zero does not
reset it. The app asks the store; the store counts atomically."""

from __future__ import annotations

import os
from datetime import date

import pytest
from fastapi.testclient import TestClient
from test_m6a_step4 import ASK, FakePipeline, FakeStore

from luatgt.api import main as api

DAY = 20_000 * 86_400  # 2024-10-04 00:00 UTC


class CountingStore(FakeStore):
    def __init__(self, cap_left: int) -> None:
        super().__init__()
        self.left = cap_left
        self.calls: list[tuple[date, int]] = []

    def take_ask(self, day: date, cap: int) -> bool:
        self.calls.append((day, cap))
        self.left -= 1
        return self.left >= 0


def _client(store: CountingStore, env: dict[str, str], now: float) -> TestClient:
    settings = api.Settings.from_env({"LUATGT_TRUSTED_PROXY": "1", **env})
    app = api.create_app(
        pipeline=FakePipeline(), store=store, settings=settings, clock=lambda: now
    )
    return TestClient(app)


def _ask(client: TestClient, ip: str) -> tuple[int, str | None]:
    r = client.post("/api/ask", json=ASK, headers={"X-Forwarded-For": ip})
    return r.status_code, r.headers.get("Retry-After")


def test_the_store_counts_with_the_utc_day_and_cap() -> None:
    store = CountingStore(cap_left=1)
    env = {"LUATGT_ASK_PER_DAY_TOTAL": "7"}
    with _client(store, env, DAY + 3600.0) as client:
        assert _ask(client, "1.1.1.1") == (200, None)
        assert _ask(client, "2.2.2.2") == (429, "82800")  # to the next UTC midnight
    assert store.calls == [(date(2024, 10, 4), 7)] * 2


def test_a_per_ip_refusal_never_reaches_the_store() -> None:
    store = CountingStore(cap_left=10)
    with _client(store, {"LUATGT_RATE_PER_DAY": "1"}, DAY + 60.0) as client:
        assert _ask(client, "1.1.1.1")[0] == 200
        assert _ask(client, "1.1.1.1")[0] == 429
    assert len(store.calls) == 1


def test_pg_store_take_ask_stops_at_the_cap() -> None:
    url = os.environ.get("LUATGT_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set LUATGT_TEST_DATABASE_URL for Postgres + pgvector")
    import psycopg

    from luatgt.db import schema
    from luatgt.db.store import PgStore

    with psycopg.connect(url) as conn:
        schema.apply(conn)
        conn.execute("DROP TABLE ask_days")  # the served DB predates the table
        conn.commit()
        store = PgStore(conn)
        day = date(1999, 1, 1)
        assert [store.take_ask(day, 2) for _ in range(3)] == [True, True, False]
        assert store.take_ask(date(1999, 1, 2), 2) is True  # a new day counts anew
        # an agent ask: 3 units more over the cap, then nobody is admitted
        assert store.take_ask(date(1999, 1, 2), None, 3) is True
        assert store.take_ask(date(1999, 1, 2), 4) is False
        assert store.take_ask(date(1999, 1, 2), 5) is True
        conn.execute("DELETE FROM ask_days WHERE day IN ('1999-01-01', '1999-01-02')")
        conn.commit()
