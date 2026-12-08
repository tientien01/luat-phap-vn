"""README result tables from run directories (plan M7 step 7).

Prints three markdown tables: overall metrics, fine accuracy by group, and
the paired differences found among the given runs (`paired-vs-<run_id>.json`
from `eval/compare.py`). Refuses runs that mix splits or dataset versions.

Usage: uv run python eval/readme_tables.py RUN_DIR [RUN_DIR ...]
"""

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from luatgt.ingest.fetch import utf8_stdio

Cell = Mapping[str, Any] | None


def _num(x: float, signed: bool) -> str:
    if not signed:
        return f"{x:.2f}"
    return f"{'−' if x < 0 else '+'}{abs(x):.2f}"  # U+2212, as in the README


def cell(m: Cell, signed: bool = False, n: bool = False) -> str:
    if not m or m.get("point") is None:
        return "–"
    lo, hi = _num(m["low"], signed), _num(m["high"], signed)
    out = f"{_num(m['point'], signed)} [{lo}, {hi}]"
    return f"{out} n={m['n']}" if n else out


def tables(runs: Sequence[tuple[Path, Mapping[str, Any], Mapping[str, Any]]]) -> str:
    t1 = [
        (
            "| Config | Fine accuracy | Citation P | Citation R | Recall@10 "
            "| Temporal precision | Refusal P / R |"
        ),
        "|---|---|---|---|---|---|---|",
    ]
    t2 = [
        "| Config | A current | B point-in-time | C cross-period | Colloquial |",
        "|---|---|---|---|---|",
    ]
    for _, record, summary in runs:
        a = summary.get("all", {})
        cells = [cell(a.get(k)) for k in ("fine_accuracy", "citation_precision")]
        cells += [cell(a.get(k)) for k in ("citation_recall", "recall@10")]
        cells.append(cell(a.get("temporal_precision")))
        cells.append(
            f"{cell(a.get('refusal_precision'))} / {cell(a.get('refusal_recall'))}"
        )
        t1.append(f"| {record['config']} | {' | '.join(cells)} |")
        groups = [
            cell(summary.get(g, {}).get("fine_accuracy"), n=True)
            for g in ("A", "B", "C", "colloquial")
        ]
        t2.append(f"| {record['config']} | {' | '.join(groups)} |")
    t3 = []
    for folder, record, _ in runs:
        for _, base, _ in runs:
            path = folder / f"paired-vs-{base['run_id']}.json"
            if base is record or not path.is_file():
                continue
            a = json.loads(path.read_text(encoding="utf-8")).get("all", {})
            keys = ("fine_accuracy", "citation_precision", "mrr", "temporal_precision")
            diffs = " | ".join(cell(a.get(k), signed=True) for k in keys)
            t3.append(f"| {record['config']} vs {base['config']} | {diffs} |")
    blocks = ["\n".join(t1), "\n".join(t2)]
    if t3:
        head = "| Run | Fine acc. | Citation P | MRR | Temporal precision |"
        blocks.append("\n".join([head, "|---|---|---|---|---|", *t3]))
    return "\n\n".join(blocks)


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    args = parser.parse_args(argv)
    runs = []
    try:
        for folder in args.runs:
            record = json.loads((folder / "run.json").read_text(encoding="utf-8"))
            summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
            runs.append((folder, record, summary))
        for key in ("split", "dataset_sha256"):  # one table, one dataset and split
            if len({r[1].get(key) for r in runs}) > 1:
                print(f"runs differ in {key}: one table per {key}", file=sys.stderr)
                return 1
        print(tables(runs))
    except (OSError, ValueError, KeyError) as e:  # JSONDecodeError is a ValueError
        print(f"{e.__class__.__name__}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
