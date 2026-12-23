"""Apply the human review (plan M3, step 6) to the drafts: dataset v1.

Reads `review.md` (one `## <id>` block per draft, exactly one ticked box among
giữ / sửa / bỏ, optional `- Sửa câu hỏi:`, `- Sửa gold:`, `- Văn nói:` lines)
and `drafts.jsonl`; writes the reviewed samples. A `Văn nói` line replaces the
question and sets `style: colloquial` (the reviewed gold is unchanged). Gold
ids are never edited here. Split stays `dev` until step 7.

`--base FILE` (plan M7 step 5): the output starts with FILE's samples,
unchanged (split included), then the reviewed drafts.

Group F (plan M9a step 1): `- Sửa dòng N: provision=…, fine_min=…, fine_max=…,
points=…, suspension=a-b` (any subset; `points=none`, `suspension=none` clear;
a new provision is checked by validate_dataset and lint_dataset) and
`- Bỏ dòng N` edit gold row N (numbered as drafted); gold_total and
gold_answer are then recomputed. `--take-per-split N` keeps the first N kept
drafts per split, in id order, and fails when a split has fewer.

Usage: uv run python eval/build_dataset.py [--drafts DIR] [--out PATH]
[--base FILE] [--take-per-split N]
"""

import argparse
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.gold_total import GoldRow, compute_total, gold_answer
from eval.schema import F_ROWS, SPLITS, DatasetError, Sample, dump_samples, load_samples
from luatgt.ingest.fetch import utf8_stdio

DECISIONS = {"giữ": "keep", "sửa": "fix", "bỏ": "drop"}
EDITS = {"Sửa câu hỏi": "question", "Sửa gold": "gold", "Văn nói": "colloquial"}
_BOX = re.compile(r"\[(x| )\] (giữ|sửa|bỏ)")
_EDIT = re.compile(r"^- (Sửa câu hỏi|Sửa gold|Văn nói): (.+)$")
_ROW_EDIT = re.compile(r"^- Sửa dòng (\d+): (.+)$")
_ROW_DROP = re.compile(r"^- Bỏ dòng (\d+)\s*$")
_EDIT_LIKE = re.compile(r"^- (?:Sửa|Bỏ|Văn nói)")
_AMOUNT = re.compile(r"\d{1,3}(?:\.\d{3})+|\d+")
_MONTHS = re.compile(r"(\d+)\s*[-–]\s*(\d+)")
_PROVISION = re.compile(r"[^#\s]+/[^#\s]+#D\d+\.K\d+[a-z]?(?:\.[a-zđ])?")
ROW_KEYS = ("provision", "fine_min", "fine_max", "points", "suspension")


@dataclass(frozen=True)
class Review:
    decision: str  # keep | fix | drop
    question: str | None = None
    gold: str | None = None
    colloquial: str | None = None
    # group F: row number (1-based, as drafted) -> GoldRow field changes
    rows: tuple[tuple[int, tuple[tuple[str, Any], ...]], ...] = ()
    drop_rows: tuple[int, ...] = ()


def parse_row_edit(text: str) -> dict[str, Any]:
    """`provision=…#D22.K3.c, fine_min=4.000.000, points=none, suspension=10-12`
    -> GoldRow fields; ValueError naming a bad part."""
    out: dict[str, Any] = {}
    seen: set[str] = set()
    for part in text.split(","):
        key, eq, value = (x.strip() for x in part.partition("="))
        if not eq or key not in ROW_KEYS or key in seen:
            raise ValueError(f"bad row edit {part.strip()!r}")
        seen.add(key)
        if key == "provision":
            if not _PROVISION.fullmatch(value):
                raise ValueError(f"bad provision {value!r}, want doc#Dn.Kn[.x]")
            out["provision_id"] = value
        elif key == "suspension":
            if value.lower() == "none":
                out["suspension_min_months"] = out["suspension_max_months"] = None
            elif (m := _MONTHS.fullmatch(value)) and 0 < int(m[1]) <= int(m[2]):
                out["suspension_min_months"] = int(m[1])
                out["suspension_max_months"] = int(m[2])
            else:
                raise ValueError(
                    f"bad suspension {value!r}, want a-b with 0 < a <= b, or none"
                )
        elif key == "points" and value.lower() == "none":
            out[key] = None
        elif _AMOUNT.fullmatch(value):
            out[key] = int(value.replace(".", ""))
        else:
            raise ValueError(f"bad {key} {value!r}")
    return out


def parse_review(text: str) -> tuple[dict[str, Review], list[str]]:
    """Reviews by sample id, and problems naming the block."""
    out: dict[str, Review] = {}
    problems: list[str] = []
    for block in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        sid, _, body = block.partition("\n")
        sid = sid.strip()
        ticked = [
            DECISIONS[word]
            for line in body.splitlines()
            if line.startswith("- [")
            for mark, word in _BOX.findall(line)
            if mark == "x"
        ]
        if len(ticked) != 1:
            problems.append(f"{sid}: {len(ticked)} boxes ticked, want 1")
            continue
        edits: dict[str, str] = {}
        rows: dict[int, tuple[tuple[str, Any], ...]] = {}
        drops: list[int] = []
        edited_rows: set[int] = set()
        for line in body.splitlines():
            line = line.strip()
            if m := _EDIT.match(line):
                key = EDITS[m[1]]
                if key in edits:
                    problems.append(f"{sid}: two '{m[1]}' lines")
                edits[key] = m[2].strip()
            elif m := _ROW_EDIT.match(line):
                n = int(m[1])
                if n in edited_rows:
                    problems.append(f"{sid}: two 'Sửa dòng {n}' lines")
                edited_rows.add(n)
                try:
                    rows[n] = tuple(parse_row_edit(m[2]).items())
                except ValueError as e:
                    problems.append(f"{sid}: Sửa dòng {n}: {e}")
            elif m := _ROW_DROP.match(line):
                if int(m[1]) in drops:
                    problems.append(f"{sid}: two 'Bỏ dòng {m[1]}' lines")
                drops.append(int(m[1]))
            elif sid.startswith("F") and _EDIT_LIKE.match(line):
                # group F (round 1, R5): a mistyped edit must not pass silently
                problems.append(f"{sid}: unknown edit line {line!r}")
        for n in sorted(edited_rows & set(drops)):
            problems.append(f"{sid}: row {n} both edited and dropped")
        decision = ticked[0]
        edited = bool(edits or rows or drops)
        if decision == "fix" and not edited:
            problems.append(f"{sid}: 'sửa' ticked but no edit line")
        if decision == "drop" and edited:
            problems.append(f"{sid}: 'bỏ' ticked but has edit lines")
        if sid in out:
            problems.append(f"{sid}: reviewed twice")
        out[sid] = Review(
            decision, **edits, rows=tuple(sorted(rows.items())), drop_rows=tuple(drops)
        )
    return out, problems


def build(
    drafts: Sequence[Sample], reviews: Mapping[str, Review]
) -> tuple[list[Sample], list[str]]:
    """Reviewed samples in draft order, and problems."""
    drafted = {d.id for d in drafts}
    problems = [
        f"{sid}: reviewed but not drafted" for sid in reviews if sid not in drafted
    ]
    out: list[Sample] = []
    for d in drafts:
        r = reviews.get(d.id)
        if r is None:
            problems.append(f"{d.id}: not reviewed")
            continue
        if r.decision == "drop":
            continue
        if d.category == "F":
            f, more = _apply_rows(d, r)
            problems += more
            if f is None:
                continue
            d = f
        elif r.rows or r.drop_rows:
            problems.append(f"{d.id}: row edits outside group F")
            continue
        s = replace(
            d,
            question=r.question or d.question,
            gold_answer=r.gold or d.gold_answer,
        )
        if r.colloquial:
            s = replace(s, question=r.colloquial, style="colloquial")
        out.append(s)
    return out, sorted(problems)


def _apply_rows(d: Sample, r: Review) -> tuple[Sample | None, list[str]]:
    """`d` with the row edits of `r` and its total and gold answer recomputed;
    None and problems when an edit is invalid."""
    assert d.gold_rows is not None
    rows: list[GoldRow | None] = list(d.gold_rows)
    problems: list[str] = []
    if r.gold:
        problems.append(f"{d.id}: group F gold is computed; use 'Sửa dòng'")
    for n, changes in r.rows:
        row = rows[n - 1] if 1 <= n <= len(rows) else None
        if row is None:
            problems.append(f"{d.id}: no row {n} to edit")
            continue
        rows[n - 1] = replace(row, **dict(changes))
    for n in r.drop_rows:
        if not 1 <= n <= len(rows):
            problems.append(f"{d.id}: no row {n} to drop")
            continue
        rows[n - 1] = None
    kept = [row for row in rows if row is not None]
    if len(kept) < F_ROWS[0]:
        problems.append(f"{d.id}: {len(kept)} rows left, want at least {F_ROWS[0]}")
    if problems:
        return None, problems
    try:
        total = compute_total(kept, d.as_of)
    except ValueError as e:
        return None, [f"{d.id}: {e}"]
    return (
        replace(
            d,
            gold_rows=tuple(kept),
            gold_total=total,
            gold_answer=gold_answer(kept, total),
            gold_provision_ids=tuple(row.provision_id for row in kept),
        ),
        [],
    )


def take_per_split(samples: Sequence[Sample], n: int) -> tuple[list[Sample], list[str]]:
    """The first `n` samples of each split in id order, and a problem per
    split with fewer."""
    ordered = sorted(samples, key=lambda s: s.id)
    taken = {sp: [s for s in ordered if s.split == sp][:n] for sp in SPLITS}
    problems = [
        f"split {sp}: {len(got)} kept drafts, want {n}"
        for sp, got in taken.items()
        if len(got) < n
    ]
    keep = {s.id for got in taken.values() for s in got}
    return [s for s in ordered if s.id in keep], problems


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drafts", type=Path, default=Path("eval/data/drafts"))
    parser.add_argument(
        "--out", type=Path, default=Path("eval/data/luatgt-temporalqa-v1.jsonl")
    )
    parser.add_argument("--base", type=Path, default=None)
    parser.add_argument("--take-per-split", type=int, default=None)
    args = parser.parse_args(argv)
    try:
        drafts = load_samples(args.drafts / "drafts.jsonl")
        text = (args.drafts / "review.md").read_text(encoding="utf-8")
        base = load_samples(args.base) if args.base else []
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    if args.base and args.out.resolve() == args.base.resolve():
        # v1 stays frozen: its sha keys the test-once guard (§11.4)
        print(f"--out {args.out}: same file as --base", file=sys.stderr)
        return 1
    reviews, problems = parse_review(text)
    samples, more = build(drafts, reviews)
    problems += more
    if args.take_per_split is not None:
        samples, more = take_per_split(samples, args.take_per_split)
        problems += more
    taken = {s.id for s in base}
    problems += [f"{d.id}: id already in {args.base}" for d in drafts if d.id in taken]
    samples = base + samples
    for p in problems:
        print(p, file=sys.stderr)
    if problems:
        return 1  # nothing written: a half-applied review is worse than none
    dump_samples(samples, args.out)
    decided = {
        d: sum(r.decision == d for r in reviews.values()) for d in DECISIONS.values()
    }
    colloquial = sum(s.style == "colloquial" for s in samples)
    print(f"{args.out}: {len(samples)} samples {decided}, {colloquial} colloquial")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
