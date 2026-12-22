"""Check the eval dataset against the consolidated corpus (plan M3, step 1).

Usage: uv run python eval/validate_dataset.py <jsonl> --current YYYY-MM-DD
[--corpus DIR] [--counts A=100,B=80,C=40,D=50,E=30,F=80]
"""

import argparse
import json
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.schema import GROUPS, DatasetError, Sample, load_samples
from eval.split import leaks
from luatgt.ingest.consolidate import Version
from luatgt.ingest.fetch import utf8_stdio


def load_corpus(
    folder: Path = Path("data/processed/consolidated"),
) -> dict[str, list[Version]]:
    """Provision id -> versions, from every M2 consolidated `*.json`."""
    corpus: dict[str, list[Version]] = {}
    for path in sorted(folder.glob("*.json")):
        for v in json.loads(path.read_text(encoding="utf-8"))["versions"]:
            version = Version(
                v["provision_id"],
                v["heading"],
                v["content"],
                date.fromisoformat(v["valid_from"]),
                date.fromisoformat(v["valid_to"]) if v["valid_to"] else None,
                v["amended_by"],
            )
            corpus.setdefault(version.provision_id, []).append(version)
    return corpus


def version_at(versions: Sequence[Version], day: date) -> Version | None:
    for v in versions:
        if v.valid_from <= day and (v.valid_to is None or day < v.valid_to):
            return v
    return None


def validate(
    samples: Sequence[Sample],
    corpus: Mapping[str, Sequence[Version]],
    current: date,
) -> list[str]:
    """Problems; per-sample ones start with the sample id, others `dataset:`."""
    problems: list[str] = []
    for s in samples:
        changed = False
        valid_ids = 0
        for pid in s.gold_provision_ids:
            if pid not in corpus:
                problems.append(f"{s.id}: gold id {pid} not in corpus")
                continue
            then = version_at(corpus[pid], s.as_of)
            if then is None:
                # group C compares periods: past-period ids need not be valid
                if s.category != "C":
                    problems.append(f"{s.id}: {pid} has no version valid at {s.as_of}")
                continue
            valid_ids += 1
            now = version_at(corpus[pid], current)
            changed |= now is None or now.content != then.content
        if s.category == "C" and s.gold_provision_ids and not valid_ids:
            problems.append(f"{s.id}: group C has no gold id valid at {s.as_of}")
        if s.category == "B":
            if s.as_of >= current:
                problems.append(f"{s.id}: group B as_of must be before {current}")
            elif not changed:
                problems.append(f"{s.id}: group B gold unchanged at {current}")
    if samples:
        share = sum(s.style == "colloquial" for s in samples) / len(samples)
        if share < 0.20:
            problems.append(f"dataset: colloquial share {share:.0%} < 20%")
    for group in GROUPS:
        in_group = [s for s in samples if s.category == group]
        n_test = sum(s.split == "test" for s in in_group)
        if group == "F":  # §11.6: dev 40 / test 40, exactly half
            if len(in_group) % 2:
                problems.append(
                    f"dataset: group F has {len(in_group)} samples, want an even count"
                )
            if n_test != len(in_group) // 2:
                problems.append(
                    f"dataset: group F has {n_test} test samples, "
                    f"want {len(in_group) // 2}"
                )
            continue
        target = round(len(in_group) / 3)
        if abs(n_test - target) > 1:
            problems.append(
                f"dataset: group {group} has {n_test} test samples, want {target}±1"
            )
    return problems


def count_problems(samples: Sequence[Sample], want: Mapping[str, int]) -> list[str]:
    """One problem per group whose size differs from `want` (SPEC §11.1)."""
    have = Counter(s.category for s in samples)
    return [
        f"dataset: group {g} has {have[g]} samples, want {n}"
        for g, n in want.items()
        if have[g] != n
    ]


def parse_counts(text: str) -> dict[str, int]:
    """`A=100,B=80` → {"A": 100, "B": 80}; argparse type (bad value → exit 2)."""
    out: dict[str, int] = {}
    for part in text.split(","):
        group, eq, n = part.partition("=")
        if not eq or group not in GROUPS or not n.isdigit():
            raise argparse.ArgumentTypeError(f"bad group count {part!r}")
        out[group] = int(n)
    return out


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--current", type=date.fromisoformat, required=True)
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/processed/consolidated")
    )
    parser.add_argument("--counts", type=parse_counts, default=None)
    args = parser.parse_args(argv)
    try:
        samples = load_samples(args.dataset)
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        print(f"{args.dataset}: invalid dataset")
        return 1
    corpus = load_corpus(args.corpus)
    if not corpus:
        print(f"{args.corpus}: no consolidated corpus (*.json)", file=sys.stderr)
        print(f"{args.dataset}: invalid corpus")
        return 1
    problems = validate(samples, corpus, args.current)
    # §11.4: tuning on dev must not see test answers (same clause = same fine);
    # kept out of validate() so its rule-5 contract stays as specified
    problems += [f"dataset: clause {k} in dev and test" for k in leaks(samples)]
    if args.counts is not None:
        problems += count_problems(samples, args.counts)
    for p in problems:
        print(p, file=sys.stderr)
    print(f"{args.dataset}: {len(samples)} samples, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
