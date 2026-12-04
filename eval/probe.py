"""Live probes (plan M6a step 1b): the API pipeline with the vehicle filter
off (E8) and on (E9) on a small user-reviewed list. Evidence, not a metric:
no split, no CI.

Usage: uv run --group embed --env-file .env python eval/probe.py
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
    lines = PROBES.read_text(encoding="utf-8").splitlines()
    probes = [json.loads(line) for line in lines]
    base = build_pipeline()
    out: list[dict[str, object]] = []
    for name, on in (("E8", False), ("E9", True)):
        pipeline = replace(base, vehicle_filter=on)
        for p in probes:
            day = date.fromisoformat(p["as_of"])
            g = pipeline.answer(p["question"], day, day)
            cited = list(dict.fromkeys(parse_citations(g.text) + raw_ids(g.text)))
            hit = any(c == p["gold"] or c.startswith(p["gold"] + ".") for c in cited)
            out.append({"config": name, "id": p["id"], "hit": hit, "cited": cited,
                        "vehicle": g.query.vehicle_type if g.query else None,
                        "answer": g.text})  # fmt: skip
            print(name, p["id"], "OK " if hit else "BAD", cited, flush=True)
    for name in ("E8", "E9"):
        hits = sum(bool(r["hit"]) for r in out if r["config"] == name)
        print(f"{name}: {hits}/{len(probes)} cite the gold provision")
    path = Path("eval/reports") / f"probes-{datetime.now(UTC):%Y%m%dT%H%M%SZ}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
