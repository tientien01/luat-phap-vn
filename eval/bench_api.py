"""Cold start and warm latency of a deployed API (plan M6b step 1; SPEC §1.5
targets: cold ≤ 60 s, warm ≤ 8 s).

cold: wait `--idle` seconds so Container Apps scales to zero, then time the
first /api/health 200 (container wake + model load) and the first ask after it.
warm: ask the first `--n` dev questions back to back, paced under the API's
per-IP limit (10/min), and report p50/p95 of the full (non-streamed) answer.

Usage: uv run python eval/bench_api.py https://<api> cold --runs 5
       uv run python eval/bench_api.py https://<api> warm --n 20
The per-IP daily limit (100) bounds one day's runs.
"""

import argparse
import json
import sys
import time
from pathlib import Path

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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    parser.add_argument("mode", choices=("cold", "warm"))
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--idle", type=int, default=900)  # > the 300 s cooldown
    parser.add_argument("--n", type=int, default=20)
    args = parser.parse_args()
    url = args.url.rstrip("/")
    with httpx.Client() as client:
        out = (
            cold(client, url, args.runs, args.idle)
            if args.mode == "cold"
            else warm(client, url, args.n)
        )
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
