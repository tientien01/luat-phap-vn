"""Distill bge-reranker-v2-m3 into lupe on a GPU (plan M10 step 4).

Runs alone, outside the repo (Kaggle or Colab, T4): it needs only this file, the
`rows.jsonl` of `eval/rerank_data.py`, and sentence-transformers with datasets
and accelerate.

  python distill_reranker.py --rows rows.jsonl --out out [--seeds 0 1 2]

1. The teacher scores every query-passage pair (logits, kept in `out/teacher.json`).
2. MarginMSE: the student learns the gap the teacher puts between the source
   passage and each other one, never a hard right or wrong label.
3. One in ten provision families is held out; the epoch with the lowest held-out
   loss is kept. `out/seed-N/` holds each model, `out/report.json` the numbers.
"""

import argparse
import hashlib
import json
import random
from collections.abc import Sequence
from pathlib import Path
from typing import Any

TEACHER = ("BAAI/bge-reranker-v2-m3", "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e")
STUDENT = (
    "syntriq/lupe-multilingual-reranker-small",
    "b61c95d623db5627c7839911f91b2c9542871de7",
)
MAX_LENGTH = 1024  # as served
NEGATIVES = 4  # per training example; a row with more gives several


def family(provision_id: str) -> str:
    """The Clause: `doc#D6.K4.b` -> `doc#D6.K4` (as `eval/split.py`)."""
    doc, _, unit = provision_id.partition("#")
    return f"{doc}#{'.'.join(unit.split('.')[:2])}"


def held_out(provision_id: str, share: int = 10) -> bool:
    """One family in `share`, the same ones for every seed and run."""
    digest = hashlib.sha256(family(provision_id).encode("utf-8")).digest()
    return digest[0] % share == 0


def usable(logits: Sequence[float]) -> bool:
    """The teacher's veto: it ranks the source passage in its top 3."""
    return sum(x >= logits[0] for x in logits[1:]) < 3


def examples(
    rows: Sequence[dict[str, Any]], logits: Sequence[Sequence[float]], seed: int
) -> list[dict[str, Any]]:
    """Query, source and NEGATIVES other passages with the teacher's logits; a
    short last group is filled with passages of the same row."""
    rng = random.Random(seed)
    out = []
    for row, scores in zip(rows, logits, strict=True):
        rest = list(range(1, len(scores)))
        rng.shuffle(rest)
        for start in range(0, len(rest), NEGATIVES):
            picks = rest[start : start + NEGATIVES]
            others = [i for i in rest if i not in picks]
            picks += others[: NEGATIVES - len(picks)]
            if len(picks) < NEGATIVES:  # under 4 passages in all: repeat one
                picks += picks[:1] * (NEGATIVES - len(picks))
            texts = {
                f"negative_{n}": row["candidates"][i] for n, i in enumerate(picks, 1)
            }
            out.append(
                {
                    "query": row["query"],
                    "positive": row["candidates"][0],
                    **texts,
                    "label": [scores[0], *(scores[i] for i in picks)],
                }
            )
    rng.shuffle(out)
    return out


def score(model: Any, rows: Sequence[dict[str, Any]], batch: int) -> list[list[float]]:
    import torch

    pairs = [(r["query"], c) for r in rows for c in r["candidates"]]
    flat = model.predict(
        pairs,
        batch_size=batch,
        activation_fn=torch.nn.Identity(),
        show_progress_bar=True,
    )
    values = iter(float(x) for x in flat)
    return [[next(values) for _ in r["candidates"]] for r in rows]


def agreement(
    teacher: Sequence[Sequence[float]], student: Sequence[Sequence[float]]
) -> dict[str, float]:
    """How far the student ranks as the teacher does, not how often it is right:
    about one row in six has a passage marked wrong that also answers."""
    same_top = pairs = kept = 0
    for t, s in zip(teacher, student, strict=True):
        same_top += max(range(len(t)), key=t.__getitem__) == max(
            range(len(s)), key=s.__getitem__
        )
        for i in range(len(t)):
            for j in range(i):
                if t[i] != t[j]:
                    pairs += 1
                    kept += (t[i] > t[j]) == (s[i] > s[j])
    return {"same_top": same_top / len(teacher), "pair_order": kept / pairs}


def train(
    rows: Sequence[dict[str, Any]],
    logits: Sequence[Sequence[float]],
    out: Path,
    seed: int,
    args: argparse.Namespace,
) -> dict[str, Any]:
    import torch
    from datasets import Dataset
    from sentence_transformers import CrossEncoder
    from sentence_transformers.cross_encoder import (
        CrossEncoderTrainer,
        CrossEncoderTrainingArguments,
        losses,
    )

    split: dict[bool, tuple[list[Any], list[Any]]] = {True: ([], []), False: ([], [])}
    for row, scores in zip(rows, logits, strict=True):
        side = split[held_out(row["provision_id"])]
        side[0].append(row)
        side[1].append(scores)
    name, revision = args.student.split("@")
    model = CrossEncoder(name, revision=revision, max_length=MAX_LENGTH)
    before = agreement(split[True][1], score(model, split[True][0], args.batch))
    trainer = CrossEncoderTrainer(
        model=model,
        args=CrossEncoderTrainingArguments(
            output_dir=str(out / f"checkpoints-{seed}"),
            num_train_epochs=args.epochs,
            per_device_train_batch_size=args.batch,
            per_device_eval_batch_size=args.batch,
            learning_rate=args.lr,
            warmup_steps=0.1,
            weight_decay=0.01,
            fp16=torch.cuda.is_available(),
            eval_strategy="epoch",
            save_strategy="epoch",
            save_total_limit=1,
            load_best_model_at_end=True,
            metric_for_best_model="eval_loss",
            greater_is_better=False,
            logging_steps=50,
            report_to="none",
            seed=seed,
        ),
        train_dataset=Dataset.from_list(examples(*split[False], seed)),
        eval_dataset=Dataset.from_list(examples(*split[True], 0)),
        loss=losses.MarginMSELoss(model),
    )
    first = trainer.evaluate()["eval_loss"]
    trainer.train()
    model.save_pretrained(str(out / f"seed-{seed}"))
    return {
        "seed": seed,
        "rows": {"train": len(split[False][0]), "held_out": len(split[True][0])},
        "held_out_loss": {
            "before": first,
            # `train` starts a new log, so `first` is not in it
            "epochs": [
                h["eval_loss"] for h in trainer.state.log_history if "eval_loss" in h
            ],
        },
        "agreement_with_teacher": {
            "before": before,
            "after": agreement(
                split[True][1], score(model, split[True][0], args.batch)
            ),
        },
    }


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rows", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--teacher", default="@".join(TEACHER))
    p.add_argument("--student", default="@".join(STUDENT))
    p.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    p.add_argument("--epochs", type=float, default=3)
    # 8 ran out of memory on a T4 (15 GB): long passages, 5 per example
    p.add_argument("--batch", type=int, default=4)
    p.add_argument("--lr", type=float, default=2e-5)
    args = p.parse_args()
    import torch
    from sentence_transformers import CrossEncoder

    args.out.mkdir(parents=True, exist_ok=True)
    data = args.rows.read_bytes()
    rows = [json.loads(x) for x in data.decode("utf-8").split("\n") if x]
    saved = args.out / "teacher.json"
    sha = hashlib.sha256(data).hexdigest()
    logits: list[list[float]] | None = None
    if saved.exists():
        old = json.loads(saved.read_text(encoding="utf-8"))
        if (old["rows_sha256"], old["teacher"]) == (sha, args.teacher):
            logits = old["logits"]
    if logits is None:
        name, revision = args.teacher.split("@")
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        teacher = CrossEncoder(
            name,
            revision=revision,
            max_length=MAX_LENGTH,
            model_kwargs={"dtype": dtype},
        )
        logits = score(teacher, rows, 32)
        del teacher
        torch.cuda.empty_cache()
        saved.write_text(
            json.dumps({"rows_sha256": sha, "teacher": args.teacher, "logits": logits}),
            encoding="utf-8",
        )
    kept = [(r, s) for r, s in zip(rows, logits, strict=True) if usable(s)]
    print(f"{len(rows)} rows, {len(rows) - len(kept)} dropped by the teacher")
    runs = []
    for seed in args.seeds:
        runs.append(
            train([r for r, _ in kept], [s for _, s in kept], args.out, seed, args)
        )
        report = {
            "rows_sha256": sha,
            "teacher": args.teacher,
            "student": args.student,
            "epochs": args.epochs,
            "batch": args.batch,
            "lr": args.lr,
            "dropped_by_teacher": len(rows) - len(kept),
            "runs": runs,
        }
        text = json.dumps(report, indent=1)
        (args.out / "report.json").write_text(text, encoding="utf-8")
        print(text, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
