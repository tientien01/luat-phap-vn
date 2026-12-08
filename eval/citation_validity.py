"""Invalid-citation rate of stored runs (plan m8-rule-sanction-and-backlog A7;
SPEC §16 *Z*): citations re-parsed from each answer that name no provision in
the corpus, or one not in force at the question's `as_of`. Group C questions
compare periods, so for them only existence is checked. No LLM calls.

Usage: uv run python eval/citation_validity.py eval/reports/<run_id> ...
"""

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.metrics.ci import bootstrap_ci
from eval.schema import Sample, load_samples
from eval.validate_dataset import load_corpus
from luatgt.generation.citations import citation_attempts, parse_citations
from luatgt.ingest.consolidate import Version


def invalid(
    answer: str, sample: Sample, corpus: Mapping[str, Sequence[Version]]
) -> tuple[int, int, int]:
    """(no such provision, not in force at `as_of`, total) citations parsed
    from one answer; group C counts existence only."""
    day = sample.as_of
    missing = stale = 0
    cited = parse_citations(answer)
    for pid in cited:
        versions = corpus.get(pid, ())
        in_force = any(
            v.valid_from <= day and (v.valid_to is None or day < v.valid_to)
            for v in versions
        )
        missing += not versions
        stale += bool(versions) and sample.category != "C" and not in_force
    return missing, stale, len(cited)


def rate(counts: Sequence[tuple[int, int, int]]) -> float:
    total = sum(c[2] for c in counts)
    return sum(c[0] + c[1] for c in counts) / total if total else float("nan")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/processed/consolidated")
    )
    args = parser.parse_args(argv)
    corpus = load_corpus(args.corpus)
    if not corpus:
        print(f"{args.corpus}: no consolidated corpus", file=sys.stderr)
        return 1
    for run in args.runs:
        record = json.loads((run / "run.json").read_text(encoding="utf-8"))
        samples = {s.id: s for s in load_samples(Path(record["dataset"]))}
        rows = (run / "results.jsonl").read_text(encoding="utf-8").splitlines()
        answers = [json.loads(r)["answer"] for r in rows]
        counts = [
            invalid(a, samples[json.loads(r)["id"]], corpus)
            for a, r in zip(answers, rows, strict=True)
        ]
        point, low, high = bootstrap_ci(counts, rate)
        missing, stale, total = (sum(c[i] for c in counts) for i in range(3))
        # mentions the parser cannot read are outside the rate (a lower bound)
        unread = sum(citation_attempts(a) for a in answers)
        bound = "" if missing + stale else f", upper bound {3 / total:.1%}"
        print(
            f"{run.name}: {missing + stale}/{total} invalid citations = "
            f"{point:.1%} (95% CI {low:.1%}-{high:.1%}{bound}; {missing} no such "
            f"provision, {stale} not in force; {unread} unparsed mentions; "
            f"{len(counts)} answers)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
