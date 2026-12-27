"""Step 0, tool sufficiency (SPEC §17.3, plan M9a step 2): scripted ideal tool
sequences on every C and F dev question, offline, no LLM.

Measure A (the gate): an oracle pick, the candidate whose provision is a gold
one when it is among the first `PICK` returned, then the tools' own total (F)
or period walk (C) must equal the gold answer. Measure B (diagnostic): the
gold record's rank per behavior, for the scripted arguments and for the whole
question as the behavior text; group E dev questions are negatives, to set a
low-score threshold from data. Exit code 1 below the gate.

Usage: uv run python -m eval.step0 [--onnx int8|fp32]
"""

import argparse
import json
import re
import statistics
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from eval.schema import Sample, load_samples

PICK = 5  # candidates an agent sees by default (lookup_violation limit)
DEEP = 20  # ranks measured for measure B
GATE = 0.95
DATASET = Path("eval/data/luatgt-temporalqa-v3.jsonl")
ARGS = Path("eval/data/step0/args.jsonl")

_PERIOD = re.compile(r"Từ\s+\d{4}-\d{2}-\d{2}[^:]*:([^:]*?)(?=Từ\s+\d{4}-|$)")
_AMOUNT = re.compile(r"(\d{1,3}(?:\.\d{3})+|\d+)\s*đồng")


@dataclass
class Outcome:
    id: str
    category: str
    correct: bool
    failure: str | None = None
    ranks: list[int | None] = field(default_factory=list)
    floor_ranks: list[int | None] = field(default_factory=list)
    top_scores: list[float] = field(default_factory=list)
    detail: dict[str, Any] = field(default_factory=dict)


def gold_ranges(answer: str) -> list[tuple[int, int]]:
    """Group C gold answer → fine (min, max) per period, in order."""
    out = []
    for m in _PERIOD.finditer(answer):
        nums = [int(n.replace(".", "")) for n in _AMOUNT.findall(m.group(1))]
        if nums:
            out.append((nums[0], nums[1] if len(nums) > 1 else nums[0]))
    return out


def merge(ranges: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """Consecutive equal ranges are one period (US-03 AC2)."""
    out: list[tuple[int, int]] = []
    for r in ranges:
        if not out or out[-1] != r:
            out.append(r)
    return out


def c_correct(
    found: Sequence[tuple[int, int]], gold: Sequence[tuple[int, int]]
) -> bool:
    """The gold periods end the found ones; older extra periods are allowed
    (the §11.2 group C rule)."""
    f, g = merge(found), merge(gold)
    return bool(g) and len(f) >= len(g) and f[len(f) - len(g) :] == g


def rank_of(candidates: Sequence[dict[str, Any]], gold: set[str]) -> int | None:
    for n, c in enumerate(candidates, 1):
        if c["provision_id"] in gold:
            return n
    return None


def ranking(ranks: Sequence[int | None]) -> dict[str, float | int]:
    n = len(ranks)
    if not n:
        return {"n": 0}
    return {
        "n": n,
        "hit@1": sum(r == 1 for r in ranks) / n,
        f"recall@{PICK}": sum(r is not None and r <= PICK for r in ranks) / n,
        f"recall@{DEEP}": sum(r is not None for r in ranks) / n,
        "mrr": sum(1 / r for r in ranks if r) / n,
    }


def _lookup(ctx: Any, behaviors: list[str], vehicle: str | None, day: date) -> Any:
    from luatgt.agent.tools import call

    return call(
        ctx,
        "lookup_violation",
        {"behaviors": behaviors, "vehicle_type": vehicle, "as_of": day.isoformat(),
         "limit": DEEP},
    )  # fmt: skip


def _resolve(ctx: Any, question: str) -> tuple[date, date, str]:
    from luatgt.agent.tools import call

    d = call(ctx, "resolve_date", {"question": question}).data
    return date.fromisoformat(d["from"]), date.fromisoformat(d["to"]), d["source"]


def run_f(ctx: Any, s: Sample, args: dict[str, Any]) -> Outcome:
    from luatgt.agent.tools import call

    assert s.gold_rows is not None and s.gold_total is not None
    out = Outcome(s.id, "F", False)
    start, end, _ = _resolve(ctx, s.question)
    if (start, end) != (s.as_of, s.as_of):
        out.detail["resolved"] = [start.isoformat(), end.isoformat()]
    day = start
    env = _lookup(ctx, args["behaviors"], args["vehicle_type"], day)
    lists = [item["candidates"] for item in (env.data or {}).get("results", [])]
    hits = {row.provision_id for row in s.gold_rows}
    # top-1 scores that are hits: the positives against group E negatives
    out.top_scores = [
        c[0]["score"] for c in lists if c and c[0]["provision_id"] in hits
    ]
    ids = []
    for row in s.gold_rows:
        best: tuple[int, dict[str, Any]] | None = None
        for cands in lists:
            r = rank_of(cands, {row.provision_id})
            if r is not None and (best is None or r < best[0]):
                best = (r, cands[r - 1])
        out.ranks.append(best[0] if best else None)
        if best is not None and best[0] <= PICK:
            ids.append(best[1]["result_id"])
            got = best[1]
            if (got["fine_min"], got["fine_max"]) != (row.fine_min, row.fine_max):
                out.detail.setdefault("row_mismatch", []).append(row.provision_id)
    if len(ids) < len(s.gold_rows):
        deep = all(r is not None for r in out.ranks)
        out.failure = "below_rank_5" if deep else "not_in_candidates"
        return out
    total = call(
        ctx, "compute_total_fine", {"result_ids": ids, "as_of": day.isoformat()}
    )
    if total.status != "ok":
        out.failure = f"total_{total.status}"
        out.detail["hint"] = total.hint
        return out
    t = total.data
    got_total = (t["fine_min"], t["fine_max"], t["points"])
    want = (s.gold_total.fine_min, s.gold_total.fine_max, s.gold_total.points)
    out.detail["total"], out.detail["gold_total"] = got_total, want
    out.correct = got_total == want
    if not out.correct:
        out.failure = (
            "wrong_record_data" if "row_mismatch" in out.detail else "wrong_total"
        )
    return out


def run_c(ctx: Any, s: Sample, args: dict[str, Any]) -> Outcome:
    out = Outcome(s.id, "C", False)
    gold_ids = set(s.gold_provision_ids)
    start, end, source = _resolve(ctx, s.question)
    if source == "default_today" or start == end:
        start = ctx.earliest  # an undated comparison spans the corpus (E11)
    behaviors = args["behaviors"][:1] or [s.question[:500]]
    # no gold hit on a day: move to the next date any record changes, a corpus
    # boundary (decree or amendment start), not a gold version start
    starts = sorted({r.valid_from for r in ctx.records})
    missed = False
    found: list[tuple[int, int]] = []
    day: date | None = start
    for _ in range(12):
        if day is None or day > end:
            break
        env = _lookup(ctx, behaviors, args["vehicle_type"], day)
        cands = env.data["results"][0]["candidates"] if env.data else []
        r = rank_of(cands, gold_ids)
        exists = any(
            g.provision_id in gold_ids
            and g.valid_from <= day
            and (g.valid_to is None or day < g.valid_to)
            for g in ctx.records
        )
        if exists:  # a day before any gold version is not a ranking miss
            out.ranks.append(r)
            if r == 1:
                out.top_scores.append(cands[0]["score"])
        if r is not None and r <= PICK:
            c = cands[r - 1]
            found.append((c["fine_min"], c["fine_max"]))
            day = date.fromisoformat(c["valid_to"]) if c["valid_to"] else None
            continue
        if r is not None:  # gold valid here but ranked below what an agent sees
            out.failure = "below_rank_5"
            break
        missed = missed or exists  # gold valid here, not in any candidate
        later = [d for d in starts if d > day]
        if not later:
            break
        day = later[0]
    gold = gold_ranges(s.gold_answer)
    out.detail["found"], out.detail["gold"] = merge(found), merge(gold)
    if not gold:
        out.failure = "gold_unparsed"
        return out
    out.correct = c_correct(found, gold)
    if out.correct:
        out.failure = None
    elif out.failure is None:
        out.failure = (
            "not_in_candidates" if missed or not found else "wrong_record_data"
        )
    return out


def floor(ctx: Any, s: Sample, vehicle: str | None) -> list[int | None]:
    """Ranks when the whole question is the behavior text."""
    day = s.as_of if s.category == "F" else _resolve(ctx, s.question)[1]
    env = _lookup(ctx, [s.question[:500]], vehicle, day)
    cands = env.data["results"][0]["candidates"] if env.data else []
    if s.gold_rows:
        return [rank_of(cands, {r.provision_id}) for r in s.gold_rows]
    return [rank_of(cands, set(s.gold_provision_ids))]


def _stats(xs: Sequence[float]) -> dict[str, float | int]:
    if not xs:
        return {"n": 0}
    return {
        "n": len(xs),
        "min": min(xs),
        "median": statistics.median(xs),
        "max": max(xs),
    }


def summarize(
    outcomes: Sequence[Outcome], negatives: Sequence[float]
) -> dict[str, Any]:
    correct = sum(o.correct for o in outcomes)
    total = len(outcomes)
    positives = [x for o in outcomes for x in o.top_scores]
    sweep = [
        {
            "threshold": t,
            "negatives_below": sum(x < t for x in negatives) / max(len(negatives), 1),
            "positives_kept": sum(x >= t for x in positives) / max(len(positives), 1),
        }
        for t in sorted({round(x, 2) for x in [*positives, *negatives]})
    ]
    return {
        "A": {
            "correct": correct,
            "total": total,
            "rate": correct / max(total, 1),
            "gate": GATE,
            "passed": total > 0 and correct / total >= GATE,
            "by_group": {
                g: f"{sum(o.correct for o in outcomes if o.category == g)}/"
                f"{sum(o.category == g for o in outcomes)}"
                for g in "CF"
            },
            "failures": dict(Counter(o.failure for o in outcomes if o.failure)),
        },
        "B": {
            name: {
                g: ranking(
                    [r for o in outcomes if o.category == g for r in getattr(o, attr)]
                )
                for g in "CF"
            }
            for name, attr in (("scripted", "ranks"), ("whole_question", "floor_ranks"))
        },
        "negatives": {
            "positives_top1": _stats(positives),
            "negatives_top1": _stats(negatives),
            "sweep": sweep,
        },
    }


def build_context(onnx: str) -> Any:
    from eval.baselines.e import MAX_SEQ_LENGTH
    from luatgt.agent.backends import behavior_matcher, offline_history
    from luatgt.agent.tools import ToolContext
    from luatgt.ingest.extract import load_violations
    from luatgt.retrieval.embed import OnnxEmbedder
    from luatgt.retrieval.rerank import CachedReranker, OnnxReranker

    records = load_violations()
    embedder = OnnxEmbedder(Path("models/onnx/bge-m3") / onnx, MAX_SEQ_LENGTH)
    reranker = CachedReranker(
        OnnxReranker(Path("models/onnx/bge-reranker-v2-m3") / onnx),
        Path("data/processed/e/rerank-cache.json"),
    )
    match = behavior_matcher(records, embedder, reranker, Path("data/processed/e"))

    def no_search(*_: Any) -> list[Any]:
        return []  # step 0 sequences do not search chunks

    return ToolContext(
        records=records,
        history=offline_history(),
        earliest=min(r.valid_from for r in records),
        current=date.today(),  # replaced per sample by its as_of
        match=match,
        search=no_search,
    )


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--onnx", choices=("fp32", "int8"), default="int8")
    parser.add_argument("--dataset", type=Path, default=DATASET)
    parser.add_argument("--args", type=Path, default=ARGS)
    parser.add_argument("--reports", type=Path, default=Path("eval/reports"))
    opts = parser.parse_args(argv)

    samples = {s.id: s for s in load_samples(opts.dataset) if s.split == "dev"}
    scripted = [
        json.loads(line)
        for line in opts.args.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    want = {s.id for s in samples.values() if s.category in "CF"}
    if missing := want - {a["id"] for a in scripted}:  # the gate counts every one
        print(f"{opts.args}: no arguments for {sorted(missing)}", file=sys.stderr)
        return 2
    base = build_context(opts.onnx)
    outcomes: list[Outcome] = []
    negatives: list[float] = []
    for a in scripted:
        s = samples[a["id"]]
        ctx = replace(base, current=s.as_of)
        if s.category == "E":
            if a["behaviors"]:
                env = _lookup(ctx, a["behaviors"], a["vehicle_type"], s.as_of)
                negatives += [
                    item["candidates"][0]["score"]
                    for item in (env.data or {}).get("results", [])
                    if item["candidates"]
                ]
            continue
        o = run_f(ctx, s, a) if s.category == "F" else run_c(ctx, s, a)
        o.floor_ranks = floor(ctx, s, a["vehicle_type"])
        outcomes.append(o)
        mark = "ok" if o.correct else f"MISS {o.failure}"
        print(f"{s.id} {mark} ranks={o.ranks[:6]}", file=sys.stderr)

    summary = summarize(outcomes, negatives)
    now = datetime.now(UTC)
    opts.reports.mkdir(parents=True, exist_ok=True)
    path = opts.reports / f"step0-{now:%Y%m%dT%H%M%SZ}.json"
    report = {
        "created": now.isoformat(),
        "dataset": opts.dataset.as_posix(),
        "args": opts.args.as_posix(),
        "onnx": opts.onnx,
        "pick": PICK,
        "summary": summary,
        "outcomes": [o.__dict__ for o in outcomes],
    }
    text = json.dumps(report, ensure_ascii=False, indent=1, default=str)
    path.write_text(text + "\n", encoding="utf-8")
    a = summary["A"]
    verdict = "PASS" if a["passed"] else "FAIL"
    print(f"A: {a['correct']}/{a['total']} ({a['rate']:.1%}) gate {GATE:.0%} {verdict}")
    print(f"report: {path}")
    return 0 if a["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
