"""Run the served system on realistic questions, for reading by hand (plan
realistic-questions): router, then agent or fast path, as `/api/ask` does.

Usage: uv run --env-file .env python eval/run_realistic.py --label baseline
  [--questions eval/data/drafts-real/open-gold.jsonl] [--ids R01 ...]
  [--today 2026-12-28] [--max-cost USD]
Environment: AZURE_OPENAI_* as in eval. DATABASE_URL and the Langfuse keys are
dropped: local corpus, no traces. The questions stay out of the public repo, so
answers go next to them, in `runs/<label>/` (`answers.jsonl`, `answers.md`)."""

import argparse
import json
import os
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

QUESTIONS = Path("eval/data/drafts-real/open-gold.jsonl")
DROPPED = ("DATABASE_URL", "LANGFUSE_PUBLIC_KEY", "LANGFUSE_SECRET_KEY")
# USD per token, gpt-4.1 list price; cached input is priced in full (upper bound)
INPUT, OUTPUT = 2.00e-6, 8.00e-6


def load(path: Path, ids: Sequence[str] | None = None) -> list[dict[str, Any]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines if line.strip()]
    if ids is not None:
        if unknown := set(ids) - {r["id"] for r in rows}:
            raise SystemExit(f"{path}: no question {sorted(unknown)}")
        rows = [r for r in rows if r["id"] in set(ids)]
    return rows


def render(row: Mapping[str, Any]) -> str:
    """One question with its expected and given answers, side by side."""
    how = f"{row['route']}, {row['intent']}, {row['seconds']} s"
    if row.get("reason"):
        how += f", {row['reason']}"
    parts = [f"## {row['id']} · {row['question']}", f"_{how}_"]
    if row.get("gold_answer"):
        parts.append(f"**Expected:** {row['gold_answer']}")
    for key in ("must", "must_not", "should"):
        if row.get(key):
            parts.append(f"**{key}:** " + "; ".join(row[key]))
    parts.append("**Answer:**\n\n" + row["answer"])
    return "\n\n".join(parts)


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--label", required=True)
    p.add_argument("--questions", type=Path, default=QUESTIONS)
    p.add_argument("--ids", nargs="+", default=None)
    p.add_argument("--part", default="1/1", help="1/2 and 2/2 run side by side")
    p.add_argument("--today", type=date.fromisoformat, default=date(2026, 12, 28))
    p.add_argument("--max-cost", type=float, default=1.0)
    args = p.parse_args(argv)
    for key in DROPPED:
        os.environ.pop(key, None)
    part, parts = map(int, args.part.split("/"))
    questions = load(args.questions, args.ids)[part - 1 :: parts]
    # one cache per part: two processes never write the same file
    cache = Path(f"data/processed/realistic/{part}-of-{parts}")

    from luatgt.agent.backends import offline_history, pipeline_context
    from luatgt.agent.loop import Agent
    from luatgt.api.main import build_pipeline
    from luatgt.generation.generate import Generated
    from luatgt.ingest.fetch import utf8_stdio
    from luatgt.llm import AzureChat, CachedChat, CachedToolChat
    from luatgt.retrieval import query_understanding as qu
    from luatgt.retrieval.rerank import CachedReranker

    utf8_stdio()
    # the gpt-4.1 deployment drives the router, the fast path and the agent
    model = AzureChat(os.environ["AZURE_OPENAI_ANSWER_DEPLOYMENT"])
    chat = CachedChat(model, cache / "chat.json")
    pipeline = build_pipeline(chat)
    assert pipeline.reranker is not None
    pipeline.reranker = CachedReranker(pipeline.reranker, cache / "rerank.json")
    assert pipeline.agent_reranker is not None
    pipeline.agent_reranker = CachedReranker(
        pipeline.agent_reranker, cache / "rerank-agent.json"
    )
    driver: Any = CachedToolChat(model, cache / "agent.json")
    ctx = pipeline_context(pipeline, offline_history(), args.today)
    agent = Agent(ctx, driver, pipeline.for_agent.answer)

    def billed() -> float:
        usage = model.usage
        return usage["prompt_tokens"] * INPUT + usage["completion_tokens"] * OUTPUT

    git = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    )
    rows: list[dict[str, Any]] = []
    for q in questions:
        if billed() > args.max_cost:
            print(f"--max-cost: billed {billed():.2f} USD; stopped", file=sys.stderr)
            break
        text, start = q["question"], time.perf_counter()
        query = qu.understand(chat, text)
        out: dict[str, Any] = {"intent": query.intent, "vehicle": query.vehicle_type}
        out["rewrite"] = query.rewritten_query
        if query.intent in qu.ROUTED:

            def fallback(
                t: str, c: date, a: date | None, query: qu.Query = query
            ) -> Generated:
                return pipeline.for_agent.answer(t, c, as_of=a, query=query)

            res = agent.run(
                [{"role": "user", "content": text}], args.today, None,
                fallback=fallback, comparison=query.intent == qu.COMPARE,
            )  # fmt: skip
            out |= {"route": "agent", "reason": res.fallback_reason}
            out |= {"answer": res.text, "messages": res.messages}
            out["picked"] = [r["result_id"] for r in res.rows]
        else:
            gen = pipeline.answer(text, args.today, query=query)
            out |= {"route": "fast", "reason": gen.refusal, "answer": gen.text}
            out |= {"top_score": gen.top_score, "problems": list(gen.problems)}
            out["context"] = [list(c.provision_ids) for c in gen.context]
        out["seconds"] = round(time.perf_counter() - start, 1)
        rows.append({**q, **out, "commit": git.stdout.strip()})
        print(q["id"], out["route"], out["intent"], out["reason"], out["seconds"],
              flush=True)  # fmt: skip
    folder = args.questions.parent / "runs" / args.label
    suffix = "" if parts == 1 else f"-{part}"
    folder.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r, ensure_ascii=False) for r in rows]
    (folder / f"answers{suffix}.jsonl").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    (folder / f"answers{suffix}.md").write_text(
        "\n\n".join(render(r) for r in rows) + "\n", encoding="utf-8"
    )
    print(f"wrote {folder}, billed {billed():.3f} USD")
    return 0 if len(rows) == len(questions) else 1


if __name__ == "__main__":
    raise SystemExit(main())
