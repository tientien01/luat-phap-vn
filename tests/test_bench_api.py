"""eval/bench_api.py: the cold-start loop waits through a starting replica."""

import httpx
import pytest

from eval import bench_api


def test_summary() -> None:
    assert bench_api.summary([5.0, 1.0, 3.0, 2.0, 4.0]) == {
        "n": 5,
        "p50_s": 3.0,
        "p95_s": 4.8,
        "max_s": 5.0,
    }


def run_cold(monkeypatch: pytest.MonkeyPatch, wake_s: float) -> tuple[list[str], dict]:
    now = [0.0]  # fake clock: the replica is up at wake_s, an ask takes 9 s
    monkeypatch.setattr(bench_api.time, "sleep", lambda s: None)
    monkeypatch.setattr(bench_api.time, "perf_counter", lambda: now[0])
    health: list[Exception | int] = [httpx.ConnectError("refused"), 503, 200]
    calls: list[str] = []

    def handle(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if request.url.path == "/api/health":
            step = health.pop(0)
            if isinstance(step, Exception):
                raise step
            if step == 200:
                now[0] = wake_s
            return httpx.Response(step)
        now[0] += 9.0
        return httpx.Response(200, json={})

    with httpx.Client(transport=httpx.MockTransport(handle)) as client:
        out = bench_api.cold(client, "http://api", runs=1, idle=0)
    return calls, out


def test_cold_asks_after_health(monkeypatch: pytest.MonkeyPatch) -> None:
    calls, out = run_cold(monkeypatch, wake_s=40.0)
    assert calls == ["/api/health"] * 3 + ["/api/ask"]
    assert out["wake"]["p50_s"] == 40.0
    assert out["first_ask"]["p50_s"] == 9.0


def test_cold_refuses_a_warm_replica(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(SystemExit, match="still up"):
        run_cold(monkeypatch, wake_s=0.3)


def test_agent_split_and_shares_add_up() -> None:
    row = {
        "seconds": 10.0,
        "steps": [
            {"tool": "lookup_violation", "ms": 3000},
            {"tool": "lookup_violation", "ms": 1000},
            {"tool": "compute_total_fine", "ms": 0},
        ],
    }
    split = bench_api.agent_split(row)
    assert split == {
        "lookup_violation": 4.0,
        "compute_total_fine": 0.0,
        "model_and_rest": 6.0,
    }
    out = bench_api.shares([(10.0, split), (30.0, {"model_and_rest": 30.0})])
    assert out["stages"]["lookup_violation"] == {"mean_s": 2.0, "share": 0.1}
    assert out["stages"]["model_and_rest"] == {"mean_s": 18.0, "share": 0.9}


def test_stage_seconds_reads_flat_metadata() -> None:
    got = bench_api.stage_seconds({"timings.rerank": "2.775", "latency_s": "7.7"})
    assert got == {"rerank": 2.775}
