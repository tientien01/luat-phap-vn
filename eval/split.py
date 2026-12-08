"""Seeded dev/test split by provision family (plan M3, step 7; SPEC §11.4).

Samples whose gold ids share a clause (points of one clause share its fine)
form one family, transitively (A001 and C009 citing the same current point are
one family), and a family never straddles dev and test. Families go to test
until every group A–E and the colloquial subset reach `round(n / 3)` test
samples within ±1; the first seed from `--seed` on that meets it is used.
Writes the dataset back with `split` set; prints the seed used.

`--keep FILE` (plan M7 step 2): samples of FILE keep their split, and so does
the rest of their family; only the other families are drawn.

Usage: uv run python eval/split.py [dataset] [--seed N] [--keep FILE]
"""

import argparse
import random
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import replace
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.schema import GROUPS, DatasetError, Sample, dump_samples, load_samples
from luatgt.ingest.fetch import utf8_stdio

TRIES = 1000


def clause_key(pid: str) -> str:
    """`doc#D6.K4.b` → `doc#D6.K4`; an Article or clause id is its own key."""
    doc, _, unit = pid.partition("#")
    return f"{doc}#{'.'.join(unit.split('.')[:2])}"


def families(samples: Sequence[Sample]) -> list[list[int]]:
    """Indexes of samples linked by a shared clause key (union-find)."""
    parent = list(range(len(samples)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    owner: dict[str, int] = {}
    for i, s in enumerate(samples):
        for key in {clause_key(p) for p in s.gold_provision_ids}:
            if key in owner:
                parent[find(i)] = find(owner[key])
            else:
                owner[key] = i
    out: dict[int, list[int]] = {}
    for i in range(len(samples)):
        out.setdefault(find(i), []).append(i)
    return list(out.values())


def _strata(s: Sample) -> list[str]:
    return [s.category] + (["colloquial"] if s.style == "colloquial" else [])


def targets(samples: Sequence[Sample]) -> dict[str, int]:
    n = Counter(k for s in samples for k in _strata(s))
    return {k: round(v / 3) for k, v in n.items()}


def split(
    samples: Sequence[Sample], seed: int, keep: Mapping[str, str] | None = None
) -> list[Sample] | None:
    """Samples with `split` set, or None when this seed misses a target by > 1.
    `keep` pins sample ids to a split, with their families; a family pinned to
    both splits raises ValueError naming its unpinned samples."""
    keep = keep or {}
    want = targets(samples)
    fams = families(samples)
    random.Random(seed).shuffle(fams)
    got: Counter[str] = Counter()
    test: set[int] = set()
    free = []
    for fam in fams:
        sides = {keep[samples[i].id] for i in fam if samples[i].id in keep}
        if len(sides) > 1:
            new = [samples[i].id for i in fam if samples[i].id not in keep]
            raise ValueError(f"{', '.join(new)}: joins a dev and a test family")
        if sides == {"test"}:
            got += Counter(k for i in fam for k in _strata(samples[i]))
            test.update(fam)
        elif not sides:
            free.append(fam)
    for fam in free:
        add = Counter(k for i in fam for k in _strata(samples[i]))
        needed = any(got[k] < want[k] for k in add)
        fits = all(got[k] + add[k] <= want[k] + 1 for k in add)
        if needed and fits:
            got += add
            test.update(fam)
    if any(abs(got[k] - want[k]) > 1 for k in want):
        return None
    return [
        replace(s, split="test" if i in test else "dev") for i, s in enumerate(samples)
    ]


def leaks(samples: Sequence[Sample]) -> list[str]:
    """Clause keys cited from both dev and test."""
    sides: dict[str, set[str]] = {}
    for s in samples:
        for p in s.gold_provision_ids:
            sides.setdefault(clause_key(p), set()).add(s.split)
    return sorted(k for k, v in sides.items() if len(v) > 1)


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dataset",
        type=Path,
        nargs="?",
        default=Path("eval/data/luatgt-temporalqa-v1.jsonl"),
    )
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--keep", type=Path, default=None)
    args = parser.parse_args(argv)
    try:
        samples = load_samples(args.dataset)
        keep = {s.id: s.split for s in load_samples(args.keep)} if args.keep else None
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    try:
        for seed in range(args.seed, args.seed + TRIES):
            if (out := split(samples, seed, keep)) is not None:
                break
        else:
            print(
                f"no seed in [{args.seed}, {args.seed + TRIES}) meets the targets",
                file=sys.stderr,
            )
            return 1
    except ValueError as e:  # a new sample bridges a dev and a test family
        print(e, file=sys.stderr)
        return 1
    dump_samples(out, args.dataset)
    test = Counter(k for s in out if s.split == "test" for k in _strata(s))
    shown = {k: test[k] for k in (*GROUPS, "colloquial")}
    print(
        f"{args.dataset}: seed {seed}, test {sum(s.split == 'test' for s in out)}/{len(out)} {shown}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
