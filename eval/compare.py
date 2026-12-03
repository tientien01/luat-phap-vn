"""Paired bootstrap difference of one run against a base run (SPEC §11.4).

Usage: uv run python eval/compare.py RUN_DIR BASE_DIR

Pairs the two runs' per-sample scores by question id and writes
RUN_DIR/paired-vs-<base run_id>.json and .md: run minus base per group and
metric, with a 95% CI from resampling the pairs (same indices for both runs).
The run's own report files are left as they are.
"""

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.report import _cell, _dump, paired_summary
from eval.run_eval import SEED
from luatgt.ingest.fetch import utf8_stdio


def _load(run_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    # split("\n"), not splitlines(): answers may hold a raw U+2028
    lines = (run_dir / "results.jsonl").read_text(encoding="utf-8").split("\n")
    return record, [json.loads(line) for line in lines if line.strip()]


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("base", type=Path)
    args = parser.parse_args(argv)
    try:
        record, rows = _load(args.run)
        base_record, base_rows = _load(args.base)
    except (OSError, json.JSONDecodeError) as e:
        print(e, file=sys.stderr)
        return 1
    # `current` dates undated questions: a different one changes E3's filter
    for key in ("dataset_sha256", "split", "current"):
        if not record.get(key) or record.get(key) != base_record.get(key):
            print(
                f"{args.run} vs {args.base}: {key} missing or differs", file=sys.stderr
            )
            return 1
    for run_dir, results in ((args.run, rows), (args.base, base_rows)):
        if len({r["id"] for r in results}) != len(results):
            print(f"{run_dir}: results.jsonl repeats an id", file=sys.stderr)
            return 1
    summary = paired_summary(rows, base_rows, SEED)
    # folder names, not run.json's run_id: the output path stays inside RUN
    run_id, base_id = args.run.resolve().name, args.base.resolve().name
    columns = list(dict.fromkeys(m for metrics in summary.values() for m in metrics))
    lines = [
        f"# {run_id} minus {base_id}",
        "",
        "Cells: mean difference [95% paired bootstrap CI] n paired samples.",
        "",
        "| slice | " + " | ".join(columns) + " |",
        "|---" * (len(columns) + 1) + "|",
        *(
            f"| {s} | " + " | ".join(_cell(metrics.get(c)) for c in columns) + " |"
            for s, metrics in summary.items()
        ),
    ]
    text = "\n".join(lines) + "\n"
    for suffix, body in ((".json", _dump(summary) + "\n"), (".md", text)):
        (args.run / f"paired-vs-{base_id}{suffix}").write_text(
            body, encoding="utf-8", newline="\n"
        )
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
