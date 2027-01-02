"""The reranker choice of plan M10 step 6 (SPEC §11.4), on one test run each.

Usage: uv run python eval/rerank_choice.py --out FILE.json
  bge=DIR lupe=DIR distill-2=DIR

Written before the test runs, so the rule cannot follow the numbers. The
reference is the whole system (A41) with the served bge, rerun on the same
commit. A candidate passes when, against it, the one-sided 95% lower bounds of
fine accuracy (groups A to C) and of total fine accuracy (group F) are above
-0.05, it refuses at least 90% of group E, and it reranks in at most half the
time. When both pass, the trained model wins only with more right answers than
the ready-made one; when none does, bge stays. Intervals resample clusters of
questions that share a gold provision.
"""

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.compare import _load
from eval.metrics.ci import (
    cluster_paired_bootstrap_diff,
    paired_bootstrap_diff,
    provision_clusters,
)
from eval.run_agent_eval import CANDIDATE_THRESHOLDS
from eval.schema import load_samples
from luatgt.ingest.fetch import utf8_stdio

REFERENCE, READY_MADE, TRAINED = "bge", "lupe", "distill-2"
CANDIDATES = (READY_MADE, TRAINED)
MARGIN = -0.05
MIN_REFUSAL = 0.90
MAX_TIME_RATIO = 0.50
TIMES = Path("eval/reports/M10-distill-dev-20270102/time.json")
SERVED_THRESHOLDS = (0.5, 0.5)  # bge: fast path refusal, agent's unlike rows
SAME = (
    "commit", "dataset_sha256", "corpus_sha256", "violations_sha256", "onnx", "current", "driver", "writer", "chat_model",
    "agent_prompt_version", "qu_prompt_version", "prefill_date", "force_finish",
    "rerank_pool", "budget_steps",
)  # fmt: skip
Rows = Mapping[str, Mapping[str, Any]]  # question id -> results.jsonl row


def _values(rows: Rows, groups: str, metric: str) -> dict[str, float]:
    return {
        i: float(r["scores"][metric])
        for i, r in rows.items()
        if r["category"] in groups and r["scores"].get(metric) is not None
    }


def _against(
    run: Rows, base: Rows, gold: Mapping[str, Sequence[str]], groups: str, metric: str
) -> dict[str, Any]:
    a, b = _values(run, groups, metric), _values(base, groups, metric)
    if not a or a.keys() != b.keys():
        raise ValueError(f"{metric} on {groups}: the runs score different questions")
    ids = sorted(a)
    cluster = provision_clusters([(i, gold[i]) for i in ids])
    x, y = [a[i] for i in ids], [b[i] for i in ids]
    # the lower end of a 90% interval is the one-sided 95% bound
    diff, low, high = cluster_paired_bootstrap_diff(
        x, y, [cluster[i] for i in ids], level=0.90
    )
    _, *per_question = paired_bootstrap_diff(x, y, level=0.90)
    return {
        "n": len(ids),
        "clusters": len(set(cluster.values())),
        "run": sum(a.values()) / len(ids),
        "base": sum(b.values()) / len(ids),
        "diff": diff,
        "ci": [low, high],
        "ci_per_question": per_question,
    }


def choose(
    runs: Mapping[str, Rows],
    gold: Mapping[str, Sequence[str]],
    ratios: Mapping[str, float],
) -> dict[str, Any]:
    missing = [n for n in (REFERENCE, *CANDIDATES) if n not in runs]
    missing += [f"time of {n}" for n in CANDIDATES if n not in ratios]
    if missing:
        raise ValueError(f"missing: {missing}")
    base = runs[REFERENCE]
    for name, rows in runs.items():
        if rows.keys() != base.keys():
            raise ValueError(f"{name}: the runs do not hold the same questions")
        for i, r in rows.items():
            if error := r["info"].get("infra_error"):
                raise ValueError(f"{name} {i}: infra error, rerun it: {error}")
    out: dict[str, Any] = {}
    for name in CANDIDATES:
        rows = runs[name]
        fine = _against(rows, base, gold, "ABC", "fine_accuracy")
        total = _against(rows, base, gold, "F", "total_fine_accuracy")
        refused = _values(rows, "E", "refusal_correct")
        if not refused or len(refused) != sum(
            r["category"] == "E" for r in rows.values()
        ):
            raise ValueError(f"{name}: a group E question has no score")
        refusal = sum(refused.values()) / len(refused)
        checks = {
            "fine": fine["ci"][0] > MARGIN,
            "total": total["ci"][0] > MARGIN,
            "refusal": refusal >= MIN_REFUSAL,
            "time": ratios[name] <= MAX_TIME_RATIO,
        }
        out[name] = {
            "fine": fine,
            "total": total,
            "refusal": refusal,
            "time_ratio": ratios[name],
            "right": round(
                sum(_values(rows, "ABC", "fine_accuracy").values())
                + sum(_values(rows, "F", "total_fine_accuracy").values())
            ),
            "checks": checks,
            "passes": all(checks.values()),
        }
    passing = [n for n in CANDIDATES if out[n]["passes"]]
    if len(passing) == 2:
        better = out[TRAINED]["right"] > out[READY_MADE]["right"]
        chosen = TRAINED if better else READY_MADE
    else:
        chosen = passing[0] if passing else REFERENCE
    return {"chosen": chosen, "candidates": out}


def check_runs(
    records: Mapping[str, Mapping[str, Any]],
    rows: Mapping[str, Rows],
    wanted: set[str],
    timed: Mapping[str, str],
) -> None:
    """Refuse runs that differ in more than the reranker and its thresholds, or
    that are not the whole test split. `timed`: weights the speed was measured on."""
    base = records.get(REFERENCE)
    if base is None:
        raise ValueError(f"{REFERENCE} is missing")
    for name, record in records.items():
        served = name == REFERENCE
        want = {
            "config": "A41" if served else f"A41-{name}",
            "split": "test",
            "dirty": False,
            "reranker": timed.get(name),
            **{k: base.get(k) for k in SAME},
        }
        want["refuse_below"], want["unlike_below"] = (
            SERVED_THRESHOLDS if served else CANDIDATE_THRESHOLDS[name]
        )
        for key, value in want.items():
            if record.get(key) != value:
                raise ValueError(f"{name}: {key} is {record.get(key)}, not {value}")
        if rows[name].keys() != wanted:
            raise ValueError(f"{name}: not exactly the questions of the test split")


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs=3, metavar="NAME=DIR")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--times", type=Path, default=TIMES)
    args = p.parse_args(argv)
    dirs = {k: Path(v) for k, _, v in (r.partition("=") for r in args.runs)}
    loaded = {k: _load(d) for k, d in dirs.items()}
    times = json.loads(args.times.read_text(encoding="utf-8"))
    records = {k: record for k, (record, _) in loaded.items()}
    rows = {k: {r["id"]: r for r in rs} for k, (_, rs) in loaded.items()}
    samples = load_samples(Path(records[REFERENCE]["dataset"]))
    wanted = {s.id for s in samples if s.split == "test"}
    check_runs(records, rows, wanted, times["names"])
    gold = {s.id: s.gold_provision_ids for s in samples}
    ratios = {n: times["models"][n]["ratio"] for n in CANDIDATES}
    out = choose(rows, gold, ratios)
    out["runs"] = {k: record["run_id"] for k, record in records.items()}
    text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
    args.out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
