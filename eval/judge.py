"""Faithfulness judge and G-Eval criterion 1 over stored test runs (SPEC
§11.2, §11.4, §11.5; plan m8-rule-sanction-and-backlog A3). No new answers:
each answer's context is rebuilt from the run's stored `retrieved` ids.

Usage (from the repo root):
  uv run python eval/judge.py RUN_DIR... [--root DIR]
      → <run>/judge.jsonl + <run>/judge-summary.json (calls the judge)
  uv run python eval/judge.py RUN_DIR... --calibration 30
      → eval/data/judge-calibration.md (blank human grades) and
        eval/data/judge-calibration-judge.jsonl (the judge's verdicts)
  uv run python eval/judge.py --agreement
      → judge–human agreement and Cohen's kappa of the filled sheet
`--root` holds data/ and models/ (corpus, raw text, bge-m3 tokenizer).
Environment: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
AZURE_OPENAI_API_VERSION and AZURE_OPENAI_DRAFT_DEPLOYMENT (gpt-4.1-mini: not
the answer model, §11.4).

Faithful = DeepEval faithfulness score >= THRESHOLD (0.5, DeepEval's default).
Context = the prompt's user message as `messages()` built it: date line, the
top k_context passages, question. E6+ records and E4+ expansions are not
rebuilt (shortcut: the judge sees less than the model did for E4+; upgrade
by storing the prompt context in run records).
"""

import argparse
import json
import os
import random
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from importlib.metadata import version
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")  # before deepeval loads

from deepeval.metrics import FaithfulnessMetric
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase

from eval.baselines import Passage
from eval.metrics.answer import is_refusal
from eval.metrics.ci import bootstrap_ci
from eval.run_eval import _corpus_sha256
from eval.schema import Sample, load_samples
from luatgt.generation.prompts import messages
from luatgt.ingest.fetch import utf8_stdio
from luatgt.llm import AzureChat, ChatModel, LLMConfigError

THRESHOLD = 0.5
JUDGE_MODEL = "gpt-4.1-mini"  # behind AZURE_OPENAI_DRAFT_DEPLOYMENT (plan A3)
PRICE_IN, PRICE_OUT = 0.40e-6, 1.60e-6  # USD per token, gpt-4.1-mini
SHEET = Path("eval/data/judge-calibration.md")
SHEET_JUDGE = Path("eval/data/judge-calibration-judge.jsonl")
CALIBRATION_SEED = 0


def states_as_of(answer: str, day: date) -> bool:
    """§11.5 criterion 1: the answer names `day` (5/1/2024, 05/01/2024, ngày 5
    tháng 1 năm 2024, leading zeros optional)."""
    d, m, y = rf"0?{day.day}", rf"0?{day.month}", str(day.year)
    patterns = (
        rf"(?<!\d){d}/{m}/{y}(?!\d)",
        rf"(?<!\d){d}\s+tháng\s+{m}\s+năm\s+{y}(?!\d)",
    )
    return any(re.search(p, answer, re.IGNORECASE) for p in patterns)


def calibration_sample(
    rows: Sequence[Mapping[str, Any]], n: int, seed: int = 0
) -> list[Mapping[str, Any]]:
    """`n` rows at random, one of each `group` first (§11.4: every group
    graded, a small one included)."""
    pool = list(rows)
    random.Random(seed).shuffle(pool)
    if n >= len(pool):
        return pool
    firsts: dict[str, Mapping[str, Any]] = {}
    for r in pool:
        firsts.setdefault(r["group"], r)
    picked = list(firsts.values())[:n]
    chosen = {id(r) for r in picked}
    return picked + [r for r in pool if id(r) not in chosen][: n - len(picked)]


def agreement(judge: Sequence[bool], human: Sequence[bool]) -> tuple[float, float]:
    """(observed agreement, Cohen's kappa); kappa is 1.0 when both raters give
    one label throughout (expected agreement 1, no 0/0)."""
    if len(judge) != len(human) or not judge:
        raise ValueError("agreement needs two equal, non-empty label lists")
    n = len(judge)
    observed = sum(j == h for j, h in zip(judge, human, strict=True)) / n
    pj, ph = sum(judge) / n, sum(human) / n
    expected = pj * ph + (1 - pj) * (1 - ph)
    if expected == 1:
        return observed, 1.0
    return observed, (observed - expected) / (1 - expected)


class Judge(DeepEvalBaseLLM):
    """DeepEval custom model over the repo's chat client (§11.5: `llm/`)."""

    def __init__(self, chat: ChatModel) -> None:
        self.chat = chat
        super().__init__(chat.name)

    def load_model(self, *args: Any, **kwargs: Any) -> "Judge":
        return self  # the chat client is the model

    def generate(self, *args: Any, **kwargs: Any) -> str:
        # no `schema` support: DeepEval parses the JSON reply itself
        return self.chat.chat([{"role": "user", "content": args[0]}])

    async def a_generate(self, *args: Any, **kwargs: Any) -> str:
        return self.generate(*args)

    def get_model_name(self, *args: Any, **kwargs: Any) -> str:
        return self.chat.name


def faithfulness(judge: Judge, question: str, context: str, answer: str) -> dict:
    metric = FaithfulnessMetric(
        threshold=THRESHOLD,
        model=judge,
        include_reason=False,  # the per-claim verdicts are kept instead
        async_mode=False,
        eval_mode="llm",
    )
    tc = LLMTestCase(input=question, actual_output=answer, retrieval_context=[context])
    metric.measure(tc, _show_indicator=False)
    return {
        "faithfulness": metric.score,
        "claims": metric.claims,
        "verdicts": [v.model_dump() for v in metric.verdicts],
    }


def pick_passages(
    retrieved: Sequence[Sequence[str]], pool: Sequence[Passage], as_of: date, k: int
) -> list[Passage]:
    """The stored top-k id tuples as passages. E chunks of one provision set
    differ by version: take an unused one valid at `as_of`, else the first
    unused (a comparison context holds several versions)."""
    by_ids: dict[tuple[str, ...], list[Passage]] = defaultdict(list)
    for p in pool:
        by_ids[p.provision_ids].append(p)
    out: list[Passage] = []
    for ids in retrieved[:k]:
        free = [p for p in by_ids.get(tuple(ids), []) if p not in out]
        if not free:
            raise KeyError(f"no passage holds {list(ids)}")

        def valid(p: Passage) -> bool:
            return p.valid_from is None or (
                p.valid_from <= as_of and (p.valid_to is None or as_of < p.valid_to)
            )

        out.append(next((p for p in free if valid(p)), free[0]))
    return out


def context_text(
    sample: Sample,
    row: Mapping[str, Any],
    run: Mapping[str, Any],
    pool: Sequence[Passage],
) -> str:
    """The prompt's user message the model answered from (prompts.messages)."""
    hits = pick_passages(row["retrieved"], pool, sample.as_of, run["k_context"])
    current = date.fromisoformat(run["current"])
    return messages(sample.question, current, hits)[1]["content"]


def score(
    sample: Sample,
    row: Mapping[str, Any],
    run: Mapping[str, Any],
    pool: Sequence[Passage],
    judge: Judge | None,
) -> dict[str, Any]:
    """One judge.jsonl row; faithfulness and criterion 1 are None (n/a) for a
    refusal or a blank answer. `judge` None: criterion 1 only."""
    answer = row["answer"]
    na = is_refusal(answer) or not answer.strip()
    out: dict[str, Any] = {
        "run": run["run_id"],
        "id": sample.id,
        "group": sample.category,
        "as_of": sample.as_of.isoformat(),
        "states_as_of": None if na else states_as_of(answer, sample.as_of),
        "faithfulness": None,
    }
    if na or judge is None:
        return out
    context = context_text(sample, row, run, pool)
    usage = getattr(judge.chat, "usage", None)
    before = dict(usage) if usage else None
    out |= faithfulness(judge, sample.question, context, answer)
    if usage and before:
        out["usage"] = {k: usage[k] - before[k] for k in usage}
    return out


def cost(usage: Mapping[str, int]) -> float:
    return usage["prompt_tokens"] * PRICE_IN + usage["completion_tokens"] * PRICE_OUT


def summarize(rows: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per group and all: mean with a 95% bootstrap CI (§11.4) of each score."""
    out: dict[str, dict[str, Any]] = {}
    for g in [*sorted({r["group"] for r in rows}), "all"]:
        out[g] = {}
        for key in ("faithfulness", "states_as_of"):
            vals = [
                float(r[key])
                for r in rows
                if r[key] is not None and (g == "all" or r["group"] == g)
            ]
            point, low, high = bootstrap_ci(vals) if vals else (None, None, None)
            out[g][key] = {"point": point, "low": low, "high": high, "n": len(vals)}
    return out


def load_run(folder: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    lines = (folder / "results.jsonl").read_text(encoding="utf-8").splitlines()
    return run, [json.loads(line) for line in lines if line.strip()]


def load_pool(config: str, root: Path) -> list[Passage]:
    """Every passage the config retrieves from, built as run_eval built it."""
    from luatgt.retrieval.embed import OnnxEmbedder

    # tokenizer only; 8192 = bge-m3's limit, so no count is capped
    count = OnnxEmbedder(root / "models/onnx/bge-m3/int8", 8192).count_tokens
    if config == "B1":
        from eval.baselines.b1 import load_passages

        return load_passages(count, root)
    from luatgt.generation.generate import passage
    from luatgt.ingest.index import load_chunks

    return [
        passage(c) for c in load_chunks(count, root / "data/processed/consolidated")
    ]


def write_sheet(items: Sequence[Mapping[str, Any]], path: Path) -> None:
    parts = [
        "# Faithfulness judge calibration (plan A3, SPEC §11.4)\n",
        (
            "Grade each answer: is every claim supported by its context? Replace "
            "`yes/no` after `human: faithful` with `yes` or `no`. The judge's "
            f"verdicts are in `{SHEET_JUDGE.as_posix()}`; read them only after "
            "grading. Then run `uv run python eval/judge.py --agreement`.\n"
        ),
    ]
    for i, it in enumerate(items, 1):
        parts += [
            f"## {i}. {it['run']} / {it['id']} (group {it['group']})\n",
            f"- as_of: {it['as_of']}\n",
            f"### Question\n\n{it['question']}\n",
            f"### Context (prompt the model saw)\n\n````text\n{it['context']}\n````\n",
            f"### Answer\n\n````text\n{it['answer']}\n````\n",
            "human: faithful yes/no\n",
        ]
    path.write_text("\n".join(parts), encoding="utf-8")


HUMAN = re.compile(r"^human: faithful (yes|no)\s*$", re.MULTILINE)


def read_agreement(sheet: Path, judged: Path) -> tuple[int, int, float, float]:
    """(graded, total, agreement, kappa) over the graded items of the sheet."""
    grades = re.findall(
        r"^human: faithful (.*)$", sheet.read_text("utf-8"), re.MULTILINE
    )
    rows = [json.loads(x) for x in judged.read_text("utf-8").splitlines() if x]
    if len(grades) != len(rows):
        raise ValueError(f"{len(grades)} sheet items vs {len(rows)} judge rows")
    pairs = [
        (r["faithfulness"] >= THRESHOLD, g.strip() == "yes")
        for g, r in zip(grades, rows, strict=True)
        if g.strip() in ("yes", "no") and r["faithfulness"] is not None
    ]
    if not pairs:
        raise ValueError(f"{sheet}: no item graded yes or no")
    obs, kappa = agreement([j for j, _ in pairs], [h for _, h in pairs])
    return len(pairs), len(rows), obs, kappa


def main(
    argv: Sequence[str] | None = None,
    chat: ChatModel | None = None,
    pools: Callable[[str, Path], list[Passage]] = load_pool,
) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*", type=Path)
    parser.add_argument("--root", type=Path, default=Path())
    parser.add_argument("--calibration", type=int, default=None, metavar="N")
    parser.add_argument("--agreement", action="store_true")
    parser.add_argument("--sheet", type=Path, default=SHEET)
    parser.add_argument("--sheet-judge", type=Path, default=SHEET_JUDGE)
    parser.add_argument("--max-cost", type=float, default=0.30)  # USD, plan A3
    args = parser.parse_args(argv)

    if args.agreement:
        try:
            graded, total, obs, kappa = read_agreement(args.sheet, args.sheet_judge)
        except (OSError, ValueError) as e:
            print(e, file=sys.stderr)
            return 1
        print(
            f"{graded}/{total} graded; agreement {obs:.3f}, Cohen's kappa "
            f"{kappa:.3f} (faithful = judge score >= {THRESHOLD})"
        )
        return 0
    if not args.runs:
        print("give at least one run folder", file=sys.stderr)
        return 1
    if chat is None:
        deployment = os.environ.get("AZURE_OPENAI_DRAFT_DEPLOYMENT", "")
        try:
            if not deployment:
                raise LLMConfigError(
                    "missing environment variables: AZURE_OPENAI_DRAFT_DEPLOYMENT"
                )
            chat = AzureChat(deployment)
        except LLMConfigError as e:
            print(e, file=sys.stderr)
            return 1
    judge = Judge(chat)

    runs = [load_run(f) for f in args.runs]
    corpus_sha = _corpus_sha256(args.root / "data/processed/consolidated")
    cache: dict[str, list[Passage]] = {}
    samples: dict[str, dict[str, Sample]] = {}
    for run, _ in runs:
        kind = "B1" if run["config"] == "B1" else "E"
        if run["config"] == "B0":
            print(f"{run['run_id']}: B0 has no context to judge", file=sys.stderr)
            return 1
        if kind not in cache:
            cache[kind] = pools(run["config"], args.root)
        if run["dataset"] not in samples:
            samples[run["dataset"]] = {
                s.id: s for s in load_samples(Path(run["dataset"]))
            }
        if run.get("corpus_sha256") != corpus_sha:
            print(f"{run['run_id']}: corpus differs from the run's", file=sys.stderr)

    def pool(run: Mapping[str, Any]) -> list[Passage]:
        return cache["B1" if run["config"] == "B1" else "E"]

    meta = {
        "judge_model": JUDGE_MODEL,
        "judge_deployment": chat.name,
        "deepeval": version("deepeval"),
        "metric": "FaithfulnessMetric",
        "threshold": THRESHOLD,
        "corpus_sha256": corpus_sha,
    }
    usage = getattr(chat, "usage", None)

    def over_budget(spent: float, worst: float) -> bool:
        if spent + worst <= args.max_cost:
            return False
        print(f"stopped: ${spent:.4f} spent, cap ${args.max_cost}", file=sys.stderr)
        return True

    if args.calibration is not None:
        rows = [
            {"run": run["run_id"], "id": r["id"], "group": r["category"]}
            for run, results in runs
            for r in results
            if r["answer"].strip() and not is_refusal(r["answer"])  # judgeable
        ]
        picked = calibration_sample(rows, args.calibration, CALIBRATION_SEED)
        by_key = {(run["run_id"], r["id"]): (run, r) for run, rs in runs for r in rs}
        items, judged, worst = [], [], 0.0
        for p in picked:
            run, row = by_key[(p["run"], p["id"])]
            s = samples[run["dataset"]][row["id"]]
            spent = cost(usage) if usage else 0.0
            if over_budget(spent, worst):
                return 1
            out = score(s, row, run, pool(run), judge)
            worst = max(worst, cost(out["usage"]) if "usage" in out else 0.0)
            judged.append({**out, **meta})
            items.append(
                {**out, "question": s.question, "answer": row["answer"],
                 "context": context_text(s, row, run, pool(run))}
            )  # fmt: skip
        write_sheet(items, args.sheet)
        args.sheet_judge.write_text(
            "".join(json.dumps(j, ensure_ascii=False) + "\n" for j in judged),
            encoding="utf-8",
        )
        spent = cost(usage) if usage else 0.0
        print(f"{args.sheet}: {len(items)} items; usage {usage}, ${spent:.4f}")
        return 0

    for folder, (run, results) in zip(args.runs, runs, strict=True):
        out_rows, worst = [], 0.0
        for row in results:
            spent = cost(usage) if usage else 0.0
            if over_budget(spent, worst):
                return 1
            s = samples[run["dataset"]][row["id"]]
            out = score(s, row, run, pool(run), judge)
            worst = max(worst, cost(out["usage"]) if "usage" in out else 0.0)
            out_rows.append(out)
        (folder / "judge.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out_rows),
            encoding="utf-8",
        )
        spent_run = {
            k: sum(r.get("usage", {}).get(k, 0) for r in out_rows)
            for k in ("calls", "prompt_tokens", "completion_tokens")
        }
        summary = {**meta, "usage": spent_run, "groups": summarize(out_rows)}
        (folder / "judge-summary.json").write_text(
            json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
        print(f"{folder}: {len(out_rows)} answers judged")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
