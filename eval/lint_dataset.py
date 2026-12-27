"""Lint the reviewed dataset for question/gold mismatches (plan M3, step 5b).

Flags what the validator cannot see: a question that drops the vehicle or a
numeric condition its source provision has, asks for more than the gold (points,
licence, "như thế nào"), a C pair whose behaviors differ, a B past provision
used twice, a D penalty question without a penalty gold, near-duplicate
questions. In group F (plan M9a step 1): a row amount absent from its
official text valid at as_of (`F-amount`), a row or ancestor with no version
valid at as_of (`F-no-version`), two rows of one clause (`F-dup-clause`),
points before 2025-01-01 (`F-points-before-2025`). A flag is a claim for a
human: accept it by adding `<id> <rule>` to the accepted file, or fix the
sample in review.md. Before proposing either,
read the reviewed question and its full source provision (both versions for
B and C); the flag text alone is often wrong.

Usage: uv run python eval/lint_dataset.py [dataset] [--corpus DIR] [--accepted PATH]
"""

import argparse
import re
import sys
from collections import Counter
from collections.abc import Collection, Mapping, Sequence
from difflib import SequenceMatcher
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.draft import CURRENT_DECREE, load_provisions
from eval.gold_total import POINTS_FROM, vnd
from eval.schema import DatasetError, Sample, load_samples
from eval.split import clause_key
from eval.validate_dataset import load_corpus, version_at
from luatgt.ingest.consolidate import Provision, Version
from luatgt.ingest.fetch import utf8_stdio

VEHICLE_TERMS = {
    "car": r"ô tô|xe hơi|xe khách|xe tải|xe buýt|xe con|xe chở",
    "motorbike": r"mô tô|xe máy|xe gắn máy",
    "bicycle": r"xe đạp|xe thô sơ|xe xích lô|xe đẩy|xe súc vật|xe vật nuôi",
    "pedestrian": r"đi bộ",
}
EXTRA_ASK = re.compile(
    r"trừ\s.{0,15}điểm|điểm\s.{0,10}giấy phép|tước|tạm giữ"
    r"|(?:xử phạt|xử lý|phạt) như thế nào",
    re.IGNORECASE,
)
QUANT = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(km/h|miligam|mg\b|tuổi|giờ|mét|tấn|phút|%)", re.IGNORECASE
)
UNIT = {"mg": "miligam"}
PAIR_MIN = 0.95  # C: behavior text past vs current, else not "the same violation"
# shortcut: a regex cannot tell a dropped exception from a reworded one, so this
# rule only warns; upgrade if reviews keep missing exceptions
WARN_ONLY = {"exception"}


def _numbers(text: str) -> set[tuple[float, str]]:
    return {
        (float(n.replace(",", ".")), UNIT.get(unit.lower(), unit.lower()))
        for n, unit in QUANT.findall(text)
    }


def _behavior(pid: str, provs: Mapping[str, Provision]) -> str:
    p = provs.get(pid)
    return p.text if p else ""


def _ancestors(pid: str) -> list[str]:
    """`doc#D6.K4.b` -> itself, `doc#D6.K4`, `doc#D6`."""
    doc, _, unit = pid.partition("#")
    parts = unit.split(".")
    return [f"{doc}#{'.'.join(parts[:n])}" for n in range(len(parts), 0, -1)]


def _official(
    pid: str,
    s: Sample,
    provs: Mapping[str, Provision],
    corpus: Mapping[str, Sequence[Version]] | None,
) -> tuple[str, list[str]]:
    """Texts of `pid` and its ancestors valid at as_of, and the ids with no
    such version. Without `corpus` (a provisions-only lint) the provision
    texts stand in."""
    texts: list[str] = []
    unversioned: list[str] = []
    for a in _ancestors(pid):
        if corpus is None:
            if (p := provs.get(a)) is not None:
                texts += [p.heading, p.text]
        elif (v := version_at(corpus.get(a, ()), s.as_of)) is not None:
            texts += [v.heading, v.content]
        else:
            unversioned.append(a)
    return "\n".join(texts), unversioned


def _amount_in(amount: int, text: str) -> bool:
    return re.search(rf"(?<![\d.]){re.escape(vnd(amount))}(?!\.?\d)", text) is not None


def lint_f(
    s: Sample,
    provs: Mapping[str, Provision],
    corpus: Mapping[str, Sequence[Version]] | None = None,
) -> list[tuple[str, str, str]]:
    """Group F flags of one sample."""
    flags: list[tuple[str, str, str]] = []
    seen: dict[str, str] = {}
    for i, r in enumerate(s.gold_rows or (), 1):
        text, unversioned = _official(r.provision_id, s, provs, corpus)
        missing = [vnd(a) for a in (r.fine_min, r.fine_max) if not _amount_in(a, text)]
        if unversioned:  # R7: never check amounts against another period's text
            flags.append(
                (
                    s.id,
                    "F-no-version",
                    f"row {i}: {', '.join(unversioned)} has no version at {s.as_of}",
                )
            )
        elif missing:
            flags.append(
                (s.id, "F-amount", f"row {i} {r.provision_id}: {', '.join(missing)}")
            )
        key = clause_key(r.provision_id)
        if key in seen:
            flags.append((s.id, "F-dup-clause", f"{seen[key]} and {r.provision_id}"))
        seen.setdefault(key, r.provision_id)
        if r.points is not None and s.as_of < POINTS_FROM:
            flags.append(
                (s.id, "F-points-before-2025", f"row {i} has {r.points} points")
            )
    return flags


def lint(
    samples: Sequence[Sample],
    provs: Mapping[str, Provision],
    corpus: Mapping[str, Sequence[Version]] | None = None,
) -> list[tuple[str, str, str]]:
    """(sample id, rule, detail) flags. `corpus` gives group F the versions
    valid at as_of; without it F amounts are checked against `provs` text."""
    flags: list[tuple[str, str, str]] = []
    for s in samples:
        q, cat = s.question, s.category
        if cat == "F":
            flags += lint_f(s, provs, corpus)
        if cat in "ABC":
            if m := EXTRA_ASK.search(q):
                flags.append((s.id, "extra-ask", m[0]))
            terms = VEHICLE_TERMS.get(s.vehicle_type or "")
            if terms and not re.search(terms, q, re.IGNORECASE):
                flags.append((s.id, "vehicle", f"no term for {s.vehicle_type}"))
            source = _behavior(s.gold_provision_ids[-1], provs)
            missing = _numbers(source) - _numbers(q)
            if missing:
                shown = ", ".join(f"{n:g} {u}" for n, u in sorted(missing))
                flags.append((s.id, "number", f"source has {shown}"))
            if (
                re.search(r"\btrừ (?:trường hợp|các trường hợp)", source)
                and "trừ" not in q
            ):
                flags.append((s.id, "exception", "source has 'trừ trường hợp'"))
        if cat == "C" and len(s.gold_provision_ids) == 2:
            a, b = (_behavior(p, provs).lower() for p in s.gold_provision_ids)
            ratio = SequenceMatcher(None, a, b).ratio()
            if ratio < PAIR_MIN:
                flags.append((s.id, "pair", f"behavior similarity {ratio:.3f}"))
        penalty_gold = any(p.startswith(CURRENT_DECREE) for p in s.gold_provision_ids)
        if cat == "D" and re.search(r"phạt", q, re.IGNORECASE) and not penalty_gold:
            flags.append((s.id, "penalty-gold", "asks about a penalty, gold has none"))
    # one provision may hold two B samples when its fine changed in between
    # (100/2019 before and after 123/2021): reuse = same id AND same gold
    past = Counter(
        (s.gold_provision_ids[0], s.gold_answer) for s in samples if s.category == "B"
    )
    flags += [
        (s.id, "b-reuse", f"{s.gold_provision_ids[0]} with the same gold twice")
        for s in samples
        if s.category == "B" and past[(s.gold_provision_ids[0], s.gold_answer)] > 1
    ]
    return flags


def load_accepted(path: Path) -> set[tuple[str, str]]:
    if not path.exists():
        return set()
    lines = path.read_text(encoding="utf-8").splitlines()
    return {
        (parts[0], parts[1])
        for line in lines
        if (parts := line.split("#")[0].split()) and len(parts) >= 2
    }


def open_flags(
    flags: Sequence[tuple[str, str, str]], accepted: Collection[tuple[str, str]]
) -> list[tuple[str, str, str]]:
    """Flags that still gate: not accepted, not warn-only."""
    return [f for f in flags if (f[0], f[1]) not in accepted and f[1] not in WARN_ONLY]


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dataset",
        type=Path,
        nargs="?",
        default=Path("eval/data/luatgt-temporalqa-v1.jsonl"),
    )
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/processed/consolidated")
    )
    parser.add_argument(
        "--accepted", type=Path, default=Path("eval/data/lint-accepted.txt")
    )
    args = parser.parse_args(argv)
    try:
        samples = load_samples(args.dataset)
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    provs = load_provisions(args.corpus)
    if not provs:
        print(f"{args.corpus}: no consolidated corpus (*.json)", file=sys.stderr)
        return 1
    flags = lint(samples, provs, load_corpus(args.corpus))
    left = open_flags(flags, load_accepted(args.accepted))
    for sid, rule, detail in flags:
        if rule in WARN_ONLY:
            print(f"{sid} {rule} (warning): {detail}", file=sys.stderr)
    for sid, rule, detail in left:
        print(f"{sid} {rule}: {detail}", file=sys.stderr)
    by_rule = Counter(rule for _, rule, _ in left)
    print(f"{args.dataset}: {len(flags)} flags, {len(left)} open {dict(by_rule)}")
    return 1 if left else 0


if __name__ == "__main__":
    raise SystemExit(main())
