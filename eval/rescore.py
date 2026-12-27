"""Rescore stored runs with the current answer metrics, no new LLM calls.

Usage: uv run python eval/rescore.py RUN_DIR [RUN_DIR ...] [--dataset PATH]

Recomputes fine accuracy, citation P/R and refusal from each run's stored
answers; retrieval scores are kept (they do not depend on the answer). The
run record keeps its original commit and gains `rescored` with the scorer's.
"""

import argparse
import hashlib
import json
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.baselines import Answer
from eval.report import summarize, write_report
from eval.run_eval import SEED, Result, _dirty, _git, score
from eval.schema import DatasetError, Sample, load_samples
from luatgt.ingest.fetch import utf8_stdio

ANSWER_METRICS = (
    "fine_accuracy",
    "total_fine_accuracy",
    "citation_precision",
    "citation_recall",
    "refusal_correct",
)


def rescore(run_dir: Path, samples: dict[str, Sample], commit: str) -> None:
    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    results = []
    text = (run_dir / "results.jsonl").read_text(encoding="utf-8")
    for line in filter(str.strip, text.split("\n")):  # answers may hold U+2028
        row = json.loads(line)
        sample = samples[row["id"]]
        fresh = score(sample, Answer(row["answer"], ()), corpus={})
        results.append(
            Result(
                sample=sample,
                answer=row["answer"],
                citations=fresh.citations,
                retrieved=tuple(tuple(ids) for ids in row["retrieved"]),
                scores=row["scores"] | {m: fresh.scores[m] for m in ANSWER_METRICS},
                empty=row["empty"],
                info=row.get("info", {}),  # E6+ facts survive a rescore
            )
        )
    record["rescored"] = {
        "commit": commit,
        "dirty": _dirty(),
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    write_report(run_dir, record, results, summarize(results, SEED))


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument(
        "--dataset", type=Path, default=Path("eval/data/luatgt-temporalqa-v1.jsonl")
    )
    args = parser.parse_args(argv)
    try:
        samples = {s.id: s for s in load_samples(args.dataset)}
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    sha = hashlib.sha256(args.dataset.read_bytes()).hexdigest()
    commit = _git("rev-parse", "HEAD")
    if not commit:
        print("git rev-parse HEAD failed", file=sys.stderr)
        return 1
    for run_dir in args.runs:
        record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        if record.get("dataset_sha256") != sha:  # gold must be the run's own
            print(f"{run_dir}: dataset hash differs from the run's", file=sys.stderr)
            return 1
    for run_dir in args.runs:
        rescore(run_dir, samples, commit)
        print(f"{run_dir}: rescored")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
