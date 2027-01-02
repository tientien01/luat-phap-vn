"""Agent smoke run on a few dev questions (plan m9a step 4f): does the loop fit
its budgets (8 tool steps, 30k tokens, 45 s) on Azure, does the prompt cache
hit, does Azure accept strict tool schemas? Dev only: not a result.

Usage: uv run --env-file .env python eval/agent_smoke.py [--f 6] [--c 4]
Environment: AZURE_OPENAI_* as in eval; AZURE_OPENAI_DRAFT_DEPLOYMENT drives
the loop (gpt-4.1-mini), AZURE_OPENAI_ANSWER_DEPLOYMENT answers fallbacks.
Runs offline over the local corpus (DATABASE_URL is ignored)."""

import argparse
import ast
import json
import os
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

DATASET = Path("eval/data/luatgt-temporalqa-v3.jsonl")
REPORTS = Path("eval/reports")
CURRENT = date(2026, 12, 23)  # the date group F was drafted against


def _value(raw: Any) -> Any:
    """Gold fields are JSON, or Python reprs in some rows."""
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return ast.literal_eval(raw)


def pick(rows: list[dict[str, Any]], n_f: int, n_c: int) -> list[dict[str, Any]]:
    dev = sorted((r for r in rows if r.get("split") == "dev"), key=lambda r: r["id"])
    f = [r for r in dev if r["category"] == "F"][:n_f]
    return f + [r for r in dev if r["category"] == "C"][:n_c]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--f", type=int, default=6)
    ap.add_argument("--c", type=int, default=4)
    ap.add_argument("--ids", nargs="*", default=None, help="run only these ids")
    opts = ap.parse_args()
    os.environ.pop("DATABASE_URL", None)  # offline: the local corpus

    from luatgt.agent.backends import offline_history, pipeline_context
    from luatgt.agent.loop import Agent
    from luatgt.agent.prompts import PROMPT_VERSION
    from luatgt.api.main import build_pipeline
    from luatgt.llm import AzureChat

    driver_name = os.environ.get("AZURE_OPENAI_DRAFT_DEPLOYMENT", "")
    if not driver_name:
        raise SystemExit("missing environment variable AZURE_OPENAI_DRAFT_DEPLOYMENT")
    rows = [json.loads(line) for line in DATASET.open(encoding="utf-8")]
    chosen = (
        [r for r in rows if r["id"] in set(opts.ids)]
        if opts.ids
        else pick(rows, opts.f, opts.c)
    )
    t0 = time.perf_counter()
    pipeline = build_pipeline()
    ctx = pipeline_context(pipeline, offline_history())
    load_s = round(time.perf_counter() - t0, 1)
    driver = AzureChat(driver_name)
    agent = Agent(ctx, driver, pipeline.for_agent.answer)
    out: list[dict[str, Any]] = []
    for r in chosen:
        as_of = date.fromisoformat(r["as_of"]) if r.get("as_of") else None
        start = time.perf_counter()
        try:
            res = agent.run(
                [{"role": "user", "content": r["question"]}], CURRENT, as_of
            )
        except Exception as exc:  # noqa: BLE001 - recorded, the run goes on
            out.append({"id": r["id"], "error": f"{type(exc).__name__}: {exc}"})
            print(r["id"], "error", exc, flush=True)
            continue
        gold, got = _value(r.get("gold_total")), res.total
        keys = ("fine_min", "fine_max", "points")
        llm = [s for s in res.steps if s.kind == "llm"]
        out.append(
            {
                "id": r["id"],
                "category": r["category"],
                "status": res.status,
                "fallback_reason": res.fallback_reason,
                "tool_steps": res.tool_steps,
                "usage": res.usage,
                "latency_s": round(time.perf_counter() - start, 2),
                "llm_calls": len(llm),
                "forced_calls": sum(s.forced for s in llm),
                "prompt_tokens_by_call": [s.prompt_tokens for s in llm],
                "llm_errors": [s.args for s in llm if s.status != "ok"],
                "rejected": sum(s.status == "rejected" for s in res.steps),
                "tools": [
                    f"{s.name}:{s.status}" for s in res.steps if s.kind == "tool"
                ],
                "total": got,
                "gold_total": gold,
                "total_matches": None
                if gold is None or got is None
                else all(got.get(k) == gold.get(k) for k in keys),
                "text": res.text[:800],
                "rejections": [
                    m["content"]
                    for m in res.messages
                    if m.get("role") == "tool"
                    and str(m.get("content", "")).startswith("finish bị từ chối")
                ],
                "finishes": [
                    c["function"]["arguments"][:1500]
                    for m in res.messages
                    if m.get("role") == "assistant"
                    for c in m.get("tool_calls") or []
                    if c["function"]["name"] == "finish"
                ],
            }
        )
        q = out[-1]
        print(r["id"], q["status"], q["fallback_reason"], q["tool_steps"],
              q["usage"], q["latency_s"], q["total_matches"], flush=True)  # fmt: skip
    REPORTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    path = REPORTS / f"agent-smoke-{stamp}.json"
    report = {
        "created": stamp,
        "driver": driver_name,
        "prompt_version": PROMPT_VERSION,
        "load_s": load_s,
        "billed": driver.usage,
        "questions": out,
    }
    path.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", path)


if __name__ == "__main__":
    main()
