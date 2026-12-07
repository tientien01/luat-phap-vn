"""Apply the human review (plan M3, step 6) to the drafts: dataset v1.

Reads `review.md` (one `## <id>` block per draft, exactly one ticked box among
giữ / sửa / bỏ, optional `- Sửa câu hỏi:`, `- Sửa gold:`, `- Văn nói:` lines)
and `drafts.jsonl`; writes the reviewed samples. A `Văn nói` line replaces the
question and sets `style: colloquial` (the reviewed gold is unchanged). Gold
ids are never edited here. Split stays `dev` until step 7.

`--base FILE` (plan M7 step 5): the output starts with FILE's samples,
unchanged (split included), then the reviewed drafts.

Usage: uv run python eval/build_dataset.py [--drafts DIR] [--out PATH]
[--base FILE]
"""

import argparse
import re
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.schema import DatasetError, Sample, dump_samples, load_samples
from luatgt.ingest.fetch import utf8_stdio

DECISIONS = {"giữ": "keep", "sửa": "fix", "bỏ": "drop"}
EDITS = {"Sửa câu hỏi": "question", "Sửa gold": "gold", "Văn nói": "colloquial"}
_BOX = re.compile(r"\[(x| )\] (giữ|sửa|bỏ)")
_EDIT = re.compile(r"^- (Sửa câu hỏi|Sửa gold|Văn nói): (.+)$")


@dataclass(frozen=True)
class Review:
    decision: str  # keep | fix | drop
    question: str | None = None
    gold: str | None = None
    colloquial: str | None = None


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
        for line in body.splitlines():
            if m := _EDIT.match(line.strip()):
                key = EDITS[m[1]]
                if key in edits:
                    problems.append(f"{sid}: two '{m[1]}' lines")
                edits[key] = m[2].strip()
        decision = ticked[0]
        if decision == "fix" and not edits:
            problems.append(f"{sid}: 'sửa' ticked but no edit line")
        if decision == "drop" and edits:
            problems.append(f"{sid}: 'bỏ' ticked but has edit lines")
        if sid in out:
            problems.append(f"{sid}: reviewed twice")
        out[sid] = Review(decision, **edits)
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
        s = replace(
            d,
            question=r.question or d.question,
            gold_answer=r.gold or d.gold_answer,
        )
        if r.colloquial:
            s = replace(s, question=r.colloquial, style="colloquial")
        out.append(s)
    return out, sorted(problems)


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drafts", type=Path, default=Path("eval/data/drafts"))
    parser.add_argument(
        "--out", type=Path, default=Path("eval/data/luatgt-temporalqa-v1.jsonl")
    )
    parser.add_argument("--base", type=Path, default=None)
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
