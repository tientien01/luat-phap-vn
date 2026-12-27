"""Export the benchmark for HuggingFace (plan M7 step 8): `data/dev.jsonl`,
`data/test.jsonl` and the dataset card `README.md` under `--out`, then print
the `hf upload` command. This script never uploads.

Refuses, writing nothing, a dataset that fails to load, has an empty split,
or cites one clause from both splits.

Usage: uv run python eval/export_hf.py [dataset] [--out DIR] [--repo OWNER/NAME]
"""

import argparse
import hashlib
import sys
from collections import Counter
from collections.abc import Sequence
from pathlib import Path

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.schema import GROUPS, SPLITS, DatasetError, Sample, dump_samples, load_samples
from eval.split import leaks
from luatgt.ingest.fetch import utf8_stdio

GROUP_NAMES = {
    "A": "Current fine",
    "B": "Point-in-time (past date, answer differs from today)",
    "C": "Cross-period comparison",
    "D": "Rules and concepts",
    "E": "Out-of-scope and false-premise traps (gold: refuse)",
    "F": "Multi-violation totals",
}

FRONT = """---
license: cc-by-4.0
language:
- vi
pretty_name: LuatGT-TemporalQA
task_categories:
- question-answering
tags:
- legal
- vietnamese
- temporal
- rag
size_categories:
- n<1K
configs:
- config_name: default
  data_files:
  - split: dev
    path: data/dev.jsonl
  - split: test
    path: data/test.jsonl
---
"""


def card(samples: Sequence[Sample], sha: str, repo: str) -> str:
    """The dataset card; every number comes from `samples`."""
    by = {sp: [s for s in samples if s.split == sp] for sp in SPLITS}
    rows = []
    for g in GROUPS:
        n = {sp: sum(s.category == g for s in by[sp]) for sp in SPLITS}
        rows.append(f"| {g} | {GROUP_NAMES[g]} | {n['dev']} | {n['test']} |")
    coll = {sp: sum(s.style == "colloquial" for s in by[sp]) for sp in SPLITS}
    drafted = sum(s.category == "F" and s.style == "colloquial" for s in samples)
    by_model = (
        f"\n\nOf these, the {drafted} in group F were worded by an LLM and checked by a"
        " human;\nthe others are written by hand."
        if drafted
        else " They are written by hand."
    )
    docs = Counter(
        doc
        for s in samples
        for doc in {p.partition("#")[0] for p in s.gold_provision_ids}
    )
    sources = "\n".join(
        f"- `{d}`: cited by {n} questions" for d, n in sorted(docs.items())
    )
    dates = sorted({s.as_of for s in samples})
    return f"""{FRONT}
# LuatGT-TemporalQA

A Vietnamese question-answering benchmark on road-traffic fines whose answer
depends on **when** the violation happened. Each question carries an `as_of`
date; the gold answer is the fine in force on that date, with the provisions
it comes from. It tests whether a retrieval-augmented system picks the
version of the law valid at that date, not only the current one.

{len(samples)} questions: {len(by["dev"])} dev, {len(by["test"])} test.

## Groups

| Group | Kind | Dev | Test |
|---|---|---|---|
{chr(10).join(rows)}
| | Total | {len(by["dev"])} | {len(by["test"])} |

{sum(coll.values())} questions ({coll["dev"]} dev, {coll["test"]} test) are
in everyday spoken Vietnamese (`style: colloquial`), to counter the lexical
overlap of LLM-drafted questions with the legal text.{by_model}

## Fields

| Field | Type | Meaning |
|---|---|---|
| `id` | string | Group letter and number, e.g. `A001` |
| `question` | string | The question, in Vietnamese |
| `as_of` | date `YYYY-MM-DD` | The date the question is asked about |
| `gold_provision_ids` | list of strings | Provisions that answer it, `<document>#D<article>.K<clause>.<point>`; empty in group E |
| `gold_answer` | string | Reference answer, with the fine amounts |
| `category` | `A`–`F` | Group, see above |
| `vehicle_type` | string or null | Vehicle the question is about |
| `split` | `dev` or `test` | Tune on dev; report on test |
| `style` | `legal` or `colloquial` | Question wording |
| `gold_rows` | list of objects, group F only | Per violation: `provision_id`, `fine_min`, `fine_max` (VND), `points`, `suspension_min_months`, `suspension_max_months` (null when none) |
| `gold_total` | object, group F only | `fine_min`, `fine_max` (sums of the rows), `points` (the highest-point violation; 0 when a violation suspends the licence; null before 2025-01-01) |

`as_of` dates range from {dates[0]} to {dates[-1]}.

## How it was built

Questions were drafted by an LLM from the provisions, then every question was
reviewed by a human (kept, fixed or dropped). The split is seeded and
stratified by group; questions citing the same clause stay in the same split,
so no clause appears in both dev and test. Tune on dev; report test results
once per system.

## Sources

Gold provisions come from these Vietnamese legal documents:

{sources}

## License

Questions, answers and annotations: **CC BY 4.0**. The quoted legal text
(fine amounts, provision wording) is official state text, which is not
protected by copyright under Article 15 of the Vietnamese Law on
Intellectual Property.

## Limitations

- {len(samples)} questions: per-group differences, especially in small
  groups, need confidence intervals.
- The law changes: answers are correct for their `as_of` date against the
  documents listed above, not for later amendments.
- Not legal advice.

## Provenance

Exported from the `luatgt-temporalqa` JSONL with sha256 `{sha}`.

## Citation

```bibtex
@misc{{luatgt_temporalqa,
  title        = {{LuatGT-TemporalQA: a temporal benchmark for Vietnamese traffic-law QA}},
  howpublished = {{\\url{{https://huggingface.co/datasets/{repo}}}}},
  year         = {{2026}}
}}
```
"""


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "dataset",
        type=Path,
        nargs="?",
        default=Path("eval/data/luatgt-temporalqa-v3.jsonl"),
    )
    parser.add_argument("--out", type=Path, default=Path("dist/hf"))
    parser.add_argument("--repo", default="tientien123/LuatGT-TemporalQA")  # plan #7
    args = parser.parse_args(argv)
    try:
        raw = args.dataset.read_bytes()
        samples = load_samples(args.dataset)
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    empty = [sp for sp in SPLITS if not any(s.split == sp for s in samples)]
    if empty:
        print(f"{args.dataset}: no {', '.join(empty)} samples", file=sys.stderr)
        return 1
    if bad := leaks(samples):
        print(
            f"{args.dataset}: clauses in both splits: {', '.join(bad)}", file=sys.stderr
        )
        return 1
    data = args.out / "data"
    data.mkdir(parents=True, exist_ok=True)
    for sp in SPLITS:
        dump_samples([s for s in samples if s.split == sp], data / f"{sp}.jsonl")
    sha = hashlib.sha256(raw).hexdigest()
    (args.out / "README.md").write_text(
        card(samples, sha, args.repo), encoding="utf-8", newline="\n"
    )
    print(f"{args.out}: {len(samples)} samples; upload with:")
    print(f"hf upload {args.repo} {args.out} --repo-type dataset")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
