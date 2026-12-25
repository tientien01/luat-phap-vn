"""Configuration choice and comparisons of plan m9a step 6 (SPEC §11.4, §11.6).

Usage: uv run python eval/agent_report.py --out FILE.json --e11 DIR --e12 DIR
  A41=DIR AMINI=DIR AHYB=DIR

Written before the test runs, so the rule cannot follow the numbers: the
reference is A41, the metric is group F total fine accuracy, a configuration
is acceptable when its one-sided 95% lower bound against A41 is above -0.05,
and the cheapest acceptable one wins. The winner is compared with E12 on F,
E11 on C and E12 on groups A to E. Intervals resample clusters of questions
that share a gold provision; the per-question interval stands beside them.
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
from eval.metrics.agent import Candidate, select_config
from eval.metrics.ci import (
    cluster_paired_bootstrap_diff,
    paired_bootstrap_diff,
    provision_clusters,
)
from eval.schema import load_samples
from luatgt.ingest.fetch import utf8_stdio

REFERENCE = "A41"
TOTAL = "total_fine_accuracy"
Rows = Mapping[str, Mapping[str, Any]]  # question id -> results.jsonl row


def paired(
    a: Rows,
    b: Rows,
    gold: Mapping[str, Sequence[str]],
    group: str,
    metric: str,
    level: float = 0.95,
) -> dict[str, Any] | None:
    """a minus b on the questions of `group` where both have the metric."""
    if a.keys() != b.keys():
        raise ValueError("the runs do not hold the same questions")
    ids = [
        i
        for i in sorted(a)
        if a[i]["category"] == group
        and a[i]["scores"].get(metric) is not None
        and b[i]["scores"].get(metric) is not None
    ]
    if not ids:
        return None
    x = [float(a[i]["scores"][metric]) for i in ids]
    y = [float(b[i]["scores"][metric]) for i in ids]
    cluster = provision_clusters([(i, gold[i]) for i in ids])
    diff, *ci = cluster_paired_bootstrap_diff(
        x, y, [cluster[i] for i in ids], level=level
    )
    _, *ci_question = paired_bootstrap_diff(x, y, level=level)
    return {
        "n": len(ids),
        "clusters": len(set(cluster.values())),
        "run": round(sum(x) / len(x), 4),
        "base": round(sum(y) / len(y), 4),
        "diff": round(diff, 4),
        "ci": [round(v, 4) for v in ci],
        "ci_per_question": [round(v, 4) for v in ci_question],
    }


def report(
    agents: Mapping[str, Rows], e11: Rows, e12: Rows, gold: Mapping[str, Sequence[str]]
) -> dict[str, Any]:
    ref = agents[REFERENCE]
    against = {
        name: paired(rows, ref, gold, "F", TOTAL, level=0.90)  # one-sided 95%
        for name, rows in agents.items()
        if name != REFERENCE
    }
    usd = {
        name: sum(float(r["info"].get("usd") or 0) for r in rows.values()) / len(rows)
        for name, rows in agents.items()
    }
    lower = {name: d["ci"][0] if d else None for name, d in against.items()}
    chosen = select_config(
        {name: Candidate(lower.get(name), usd[name]) for name in agents}, REFERENCE
    )
    metrics = sorted({m for r in e12.values() for m in r["scores"]})
    return {
        "chosen": chosen,
        "usd_per_question": {k: round(v, 5) for k, v in usd.items()},
        "f_vs_reference_90ci": against,
        "f_vs_e12": {k: paired(v, e12, gold, "F", TOTAL) for k, v in agents.items()},
        "c_vs_e11": {
            k: paired(v, e11, gold, "C", "fine_accuracy") for k, v in agents.items()
        },
        "chosen_vs_e12": {
            g: {m: d for m in metrics if (d := paired(agents[chosen], e12, gold, g, m))}
            for g in "ABCDE"
        },
    }


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("runs", nargs="+", metavar="CONFIG=DIR")
    p.add_argument("--e11", type=Path, required=True)
    p.add_argument("--e12", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args(argv)
    dirs = {k: Path(v) for k, _, v in (r.partition("=") for r in args.runs)}
    loaded = {
        k: _load(d) for k, d in {**dirs, "E11": args.e11, "E12": args.e12}.items()
    }
    base = loaded["E12"][0]
    for name, (record, _) in loaded.items():
        if record.get("config") != name:
            print(f"{name}: the folder holds {record.get('config')}", file=sys.stderr)
            return 1
        for key in ("dataset_sha256", "split", "current"):
            if record.get(key) != base.get(key):
                print(f"{name} vs E12: {key} differs", file=sys.stderr)
                return 1
    gold = {s.id: s.gold_provision_ids for s in load_samples(Path(base["dataset"]))}
    rows = {k: {r["id"]: r for r in rs} for k, (_, rs) in loaded.items()}
    out = report({k: rows[k] for k in dirs}, rows["E11"], rows["E12"], gold)
    out["runs"] = {k: record["run_id"] for k, (record, _) in loaded.items()}
    text = json.dumps(out, ensure_ascii=False, indent=1) + "\n"
    args.out.write_text(text, encoding="utf-8", newline="\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
