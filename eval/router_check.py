"""Router accuracy on dev (plan m9a step 5d, SPEC §11.6): query
understanding alone, the served prompt and model; groups C and F should get
a routed intent (agent), A, B, D, E should not (fast path). Dev only: the
test-split number is step 6.

Usage: uv run --env-file .env python eval/router_check.py [--split dev]
Environment: AZURE_OPENAI_* as in eval; AZURE_OPENAI_ANSWER_DEPLOYMENT is the
model the API uses for understanding."""

import argparse
import json
import os
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from luatgt.retrieval import query_understanding as qu

DATASET = Path("eval/data/luatgt-temporalqa-v3.jsonl")
REPORTS = Path("eval/reports")
TO_AGENT = {"C", "F"}  # §11.6


def score(rows: list[dict[str, Any]], intents: list[str]) -> dict[str, Any]:
    """Accuracy overall and per group; each miss with its intent."""
    by_group: dict[str, Counter[str]] = defaultdict(Counter)
    misses = []
    for r, intent in zip(rows, intents, strict=True):
        want = r["category"] in TO_AGENT
        got = intent in qu.ROUTED
        by_group[r["category"]]["n"] += 1
        by_group[r["category"]]["ok"] += want == got
        if want != got:
            misses.append({"id": r["id"], "intent": intent, "question": r["question"]})
    n = sum(c["n"] for c in by_group.values())
    ok = sum(c["ok"] for c in by_group.values())
    return {
        "n": n,
        "accuracy": round(ok / n, 4) if n else None,
        "groups": {
            g: {"n": c["n"], "accuracy": round(c["ok"] / c["n"], 4)}
            for g, c in sorted(by_group.items())
        },
        "intents": dict(Counter(intents)),
        "misses": misses,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="dev")
    parser.add_argument("--workers", type=int, default=8)
    opts = parser.parse_args()
    from luatgt.llm import AzureChat

    deployment = os.environ.get("AZURE_OPENAI_ANSWER_DEPLOYMENT", "")
    if not deployment:
        raise SystemExit("missing environment variable AZURE_OPENAI_ANSWER_DEPLOYMENT")
    rows = [
        r
        for line in DATASET.open(encoding="utf-8")
        if (r := json.loads(line)).get("split") == opts.split
    ]
    chat = AzureChat(deployment)
    with ThreadPoolExecutor(opts.workers) as pool:
        queries = list(pool.map(lambda r: qu.understand(chat, r["question"]), rows))
    report = {
        "split": opts.split,
        "model": deployment,
        "prompt_version": qu.PROMPT_VERSION,
        **score(rows, [q.intent for q in queries]),
    }
    REPORTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = REPORTS / f"router-{opts.split}-{stamp}.json"
    out.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({k: report[k] for k in ("n", "accuracy", "groups")}, indent=2))
    print(f"misses: {len(report['misses'])} -> {out}")


if __name__ == "__main__":
    main()
