"""M8 step A4: global daily ask cap and the lower per-IP day limit."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from test_m6a_step4 import ASK, FakePipeline

from luatgt.api import main as api

DAY = 20_000 * 86_400
BIG = "1000"


def _client(env: dict[str, str], now: list[float]) -> TestClient:
    settings = api.Settings.from_env({"LUATGT_TRUSTED_PROXY": "1", **env})
    app = api.create_app(
        pipeline=FakePipeline(), settings=settings, clock=lambda: now[0]
    )
    return TestClient(app)


def _ask(client: TestClient, ip: str) -> int:
    return client.post(
        "/api/ask", json=ASK, headers={"X-Forwarded-For": ip}
    ).status_code


def test_defaults() -> None:
    # Plan A4 decisions 2026-12-08: total 100/day, per-IP 20/day (40 since 2026-12-27), per-minute 10.
    settings = api.Settings.from_env({})
    assert (settings.rate_per_day, settings.rate_per_minute) == (40, 10)
    assert getattr(settings, "ask_per_day_total", None) == 100


def test_global_cap_429_with_retry_after() -> None:
    # Criterion 1: over LUATGT_ASK_PER_DAY_TOTAL -> 429 + Retry-After to UTC midnight.
    now = [DAY + 3600.0]
    env = {
        "LUATGT_ASK_PER_DAY_TOTAL": "3",
        "LUATGT_RATE_PER_DAY": BIG,
        "LUATGT_RATE_PER_MINUTE": BIG,
    }
    with _client(env, now) as client:
        assert [_ask(client, f"192.0.2.{i}") for i in range(1, 4)] == [200, 200, 200]
        response = client.post(
            "/api/ask", json=ASK, headers={"X-Forwarded-For": "192.0.2.9"}
        )
    assert response.status_code == 429
    assert response.headers.get("Retry-After") == str(86_400 - 3600)


def test_per_ip_default_is_40_per_day() -> None:
    # Criterion 2: the per-IP day limit default is 40 (SPEC v0.38).
    now = [DAY + 10.0]
    env = {"LUATGT_RATE_PER_MINUTE": BIG, "LUATGT_ASK_PER_DAY_TOTAL": BIG}
    with _client(env, now) as client:
        codes = [_ask(client, "192.0.2.1") for _ in range(41)]
    assert codes == [200] * 40 + [429]


def test_per_ip_refusal_does_not_use_global_cap() -> None:
    # Criterion 3: refused-by-IP requests must not count toward the global cap.
    now = [DAY + 10.0]
    env = {
        "LUATGT_ASK_PER_DAY_TOTAL": "3",
        "LUATGT_RATE_PER_DAY": "1",
        "LUATGT_RATE_PER_MINUTE": BIG,
    }
    with _client(env, now) as client:
        assert _ask(client, "192.0.2.1") == 200
        assert [_ask(client, "192.0.2.1") for _ in range(5)] == [429] * 5
        assert [_ask(client, "192.0.2.2"), _ask(client, "192.0.2.3")] == [200, 200]
        assert _ask(client, "192.0.2.4") == 429


def test_global_cap_resets_next_utc_day() -> None:
    # Criterion 4: the global count resets at the next UTC day.
    now = [DAY + 100.0]
    env = {
        "LUATGT_ASK_PER_DAY_TOTAL": "2",
        "LUATGT_RATE_PER_DAY": BIG,
        "LUATGT_RATE_PER_MINUTE": BIG,
    }
    with _client(env, now) as client:
        assert [_ask(client, "192.0.2.1"), _ask(client, "192.0.2.2")] == [200, 200]
        assert _ask(client, "192.0.2.3") == 429
        now[0] = DAY + 86_400 + 1
        assert _ask(client, "192.0.2.3") == 200


@pytest.mark.parametrize("value", ["0", "-1"])
def test_total_below_one_rejected(value: str) -> None:
    # Criterion 5: from_env rejects a total below 1 like the other limits.
    with pytest.raises(ValueError):
        api.Settings.from_env({"LUATGT_ASK_PER_DAY_TOTAL": value})
