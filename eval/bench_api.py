"""Cold start and warm latency of a deployed API (plan M6b step 1; SPEC §1.5
targets: cold ≤ 60 s, warm ≤ 8 s).

cold: wait `--idle` seconds so Container Apps scales to zero, then time the
first /api/health 200 (container wake + model load) and the first ask after it.
stages: ask `--n` fast (A, B) and `--agent` agent (F, C) dev questions and
split each answer's time by stage: agent tools from the answer's steps, the
fast path's stages from its Langfuse trace (LANGFUSE_* variables).
warm: ask the first `--n` dev questions back to back, paced under the API's
per-IP limit (10/min), and report p50/p95 of the full (non-streamed) answer.

Usage: uv run python eval/bench_api.py https://<api> cold --runs 5
       uv run python eval/bench_api.py https://<api> warm --n 20
       uv run --env-file .env python eval/bench_api.py https://<api> stages \
           --n 9 --agent 10 --out stages.json
The per-IP daily limit (40; 100 units a day for all clients, an agent ask 4) bounds one day's runs.
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import httpx
import numpy as np

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

PACE_S = 6.5  # > 60 s / 10 asks per minute
WAKE_LIMIT_S = 300
WARM_S = 5.0  # loading the two ONNX models alone takes longer


def summary(seconds: list[float]) -> dict[str, float]:
    return {
        "n": len(seconds),
        "p50_s": round(float(np.percentile(seconds, 50)), 1),
        "p95_s": round(float(np.percentile(seconds, 95)), 1),
        "max_s": round(max(seconds), 1),
    }


def ask(client: httpx.Client, url: str, question: str) -> float:
    t = time.perf_counter()
    r = client.post(f"{url}/api/ask", json={"question": question}, timeout=120)
    r.raise_for_status()
    return time.perf_counter() - t


def cold(client: httpx.Client, url: str, runs: int, idle: int) -> dict[str, object]:
    wake: list[float] = []
    first: list[float] = []
    for i in range(runs):
        print(f"run {i + 1}/{runs}: idle {idle} s", file=sys.stderr, flush=True)
        time.sleep(idle)
        t = time.perf_counter()
        while True:  # the ingress holds or 5xx's the request while the replica starts
            try:
                if client.get(f"{url}/api/health", timeout=60).status_code == 200:
                    break
            except httpx.TransportError:
                pass
            if time.perf_counter() - t > WAKE_LIMIT_S:
                raise SystemExit(f"no healthy replica after {WAKE_LIMIT_S} s")
            time.sleep(1)
        woke = time.perf_counter() - t
        if woke < WARM_S:  # a running replica answers health at once
            raise SystemExit(
                f"health answered in {woke:.1f} s: a replica was still up"
                " (minReplicas 0? longer --idle?)"
            )
        wake.append(woke)
        first.append(ask(client, url, "Vượt đèn đỏ bị phạt bao nhiêu?"))
    return {"mode": "cold", "wake": summary(wake), "first_ask": summary(first)}


def warm(client: httpx.Client, url: str, n: int) -> dict[str, object]:
    from eval.schema import load_samples

    samples = [
        s
        for s in load_samples(Path("eval/data/luatgt-temporalqa-v1.jsonl"))
        if s.split == "dev"
    ][:n]
    ask(client, url, samples[0].question)  # wake up; not counted
    seconds = []
    for s in samples:
        time.sleep(PACE_S)
        seconds.append(ask(client, url, s.question))
    return {"mode": "warm", "ask": summary(seconds)}


def langfuse_timings(trace_ids: list[str]) -> dict[str, dict[str, float]]:
    """Stage seconds the API recorded per trace; the export takes a while."""
    from langfuse import Langfuse

    base = os.environ.get("LANGFUSE_BASE_URL") or os.environ.get("LANGFUSE_HOST")
    api = Langfuse(base_url=base or None).api
    found: dict[str, dict[str, float]] = {}
    for _ in range(12):
        for tid in [t for t in trace_ids if t not in found]:
            got = api.observations.get_many(
                trace_id=tid, name="ask", fields="core,metadata", limit=1
            )
            if got.data:
                found[tid] = stage_seconds(_field(got.data[0], "metadata") or {})
        if len(found) == len(trace_ids):
            break
        time.sleep(10)
    return found


def stage_seconds(metadata: dict[str, Any]) -> dict[str, float]:
    """Langfuse returns nested metadata flat: `timings.rerank`: "2.775"."""
    return {
        k.removeprefix("timings."): float(v)
        for k, v in metadata.items()
        if k.startswith("timings.")
    }


def _field(o: Any, name: str) -> Any:
    return o.get(name) if isinstance(o, dict) else getattr(o, name)


def agent_split(row: dict[str, Any]) -> dict[str, float]:
    """Seconds per tool from the answer's steps; the rest is model and network."""
    out: dict[str, float] = {}
    for s in row["steps"]:
        out[s["tool"]] = out.get(s["tool"], 0.0) + s["ms"] / 1000
    out["model_and_rest"] = row["seconds"] - sum(out.values())
    return out


def shares(rows: list[tuple[float, dict[str, float]]]) -> dict[str, Any]:
    """Total latency, and each stage's mean seconds and share of the time."""
    total = sum(sec for sec, _ in rows)
    names = sorted({k for _, split in rows for k in split})
    sums = {k: sum(split.get(k, 0.0) for _, split in rows) for k in names}
    return {
        "latency": summary([sec for sec, _ in rows]),
        "stages": {
            k: {"mean_s": round(v / len(rows), 2), "share": round(v / total, 3)}
            for k, v in sums.items()
        },
    }


def stages(
    client: httpx.Client, url: str, n_fast: int, n_agent: int, out: Path | None
) -> dict[str, object]:
    from eval.schema import load_samples

    dev = [
        s
        for s in load_samples(Path("eval/data/luatgt-temporalqa-v3.jsonl"))
        if s.split == "dev"
    ]
    fast = [s for s in dev if s.category in "AB"]
    hard = [s for s in dev if s.category in "FC"]
    # evenly spread over the groups, not the first questions of one
    picked = [fast[i * len(fast) // n_fast] for i in range(n_fast)]
    picked += [hard[i * len(hard) // n_agent] for i in range(n_agent)]
    rows: list[dict[str, Any]] = []
    for s in picked:
        time.sleep(PACE_S)
        t = time.perf_counter()
        r = client.post(f"{url}/api/ask", json={"question": s.question}, timeout=120)
        if r.status_code == 429:  # a daily limit: keep what was measured
            print(f"limit reached after {len(rows)} asks", file=sys.stderr)
            break
        r.raise_for_status()
        seconds = round(time.perf_counter() - t, 2)
        body = r.json()
        rows.append(
            {
                "id": s.id,
                "seconds": seconds,
                "route": body.get("route", "fast"),
                "fallback_reason": body.get("fallback_reason"),
                "trace_id": body["trace_id"],
                "steps": body.get("steps", []),
            }
        )
        print(s.id, rows[-1]["route"], seconds, file=sys.stderr, flush=True)
    quick = [row for row in rows if row["route"] == "fast"]
    agent = [row for row in rows if row["route"] == "agent"]
    times = langfuse_timings([row["trace_id"] for row in quick])
    for row in quick:
        row["timings"] = times.get(row["trace_id"])
    if out is not None:
        out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")
    timed = [(r["seconds"], r["timings"]) for r in quick if r["timings"]]
    return {
        "mode": "stages",
        "fast": shares(timed) if timed else None,
        "agent": shares([(r["seconds"], agent_split(r)) for r in agent])
        if agent
        else None,
        "fallbacks": sum(r["route"] == "fallback" for r in rows),
        "fast_without_timings": len(quick) - len(timed),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("mode", choices=("cold", "warm", "stages"))
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--idle", type=int, default=900)  # > the 300 s cooldown
    parser.add_argument("--n", type=int, default=20)
    parser.add_argument("--agent", type=int, default=10)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    url = args.url.rstrip("/")
    with httpx.Client() as client:
        if args.mode == "cold":
            out = cold(client, url, args.runs, args.idle)
        elif args.mode == "warm":
            out = warm(client, url, args.n)
        else:
            out = stages(client, url, args.n, args.agent, args.out)
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
