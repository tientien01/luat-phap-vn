"""Live probes (plan M6a step 1b, M7 step 1): the API pipeline with rerank
scored against the question (E9) and as served (E10) on a small
user-reviewed list. Evidence, not a metric: no split, no CI.

Usage: uv run --env-file .env python eval/probe.py [probes.jsonl]
"""

import json
import sys
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path

from luatgt.api.main import build_pipeline
from luatgt.generation.citations import parse_citations
from luatgt.generation.verify import raw_ids
from luatgt.ingest.fetch import utf8_stdio

PROBES = Path("eval/data/probes-m6a-vehicle.jsonl")


def main() -> int:
    utf8_stdio()
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else PROBES
    lines = path.read_text(encoding="utf-8").splitlines()
    probes = [json.loads(line) for line in lines]
    base = build_pipeline()
    out: list[dict[str, object]] = []
    for name, mode in (("E9", "question"), ("E10", base.rerank_with)):
        pipeline = replace(base, rerank_with=mode)
        for p in probes:
            day = date.fromisoformat(p["as_of"])
            g = pipeline.answer(p["question"], day, day)
            gold = p["gold"]
            cited = list(dict.fromkeys(parse_citations(g.text) + raw_ids(g.text)))
            cites = any(c == gold or c.startswith(gold + ".") for c in cited)
            # the gold point sits in a chunk of itself, an ancestor or a descendant
            in_context = any(
                pid == gold or gold.startswith(pid + ".") or pid.startswith(gold + ".")
                for c in g.context
                for pid in c.provision_ids
            )
            hit = cites and in_context and not g.problems
            out.append({"config": name, "id": p["id"], "hit": hit, "cites": cites,
                        "in_context": in_context, "problems": list(g.problems),
                        "cited": cited,
                        "vehicle": g.query.vehicle_type if g.query else None,
                        "answer": g.text})  # fmt: skip
            print(name, p["id"], "OK " if hit else "BAD", cited,
                  "" if in_context else "(gold not in context)",
                  "" if not g.problems else f"problems={list(g.problems)}",
                  flush=True)  # fmt: skip
    for name in ("E9", "E10"):
        hits = sum(bool(r["hit"]) for r in out if r["config"] == name)
        print(
            f"{name}: {hits}/{len(probes)} cite the gold provision, "
            "backed by the context, with no verification problem"
        )
    path = Path("eval/reports") / f"probes-{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
