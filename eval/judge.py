"""Faithfulness judge and G-Eval criterion 1 over stored test runs (SPEC
§11.2, §11.4, §11.5; plan m8-rule-sanction-and-backlog A3). No new answers:
each answer's context is rebuilt from the run's stored `retrieved` ids.

Usage (from the repo root):
  uv run python eval/judge.py RUN_DIR... [--root DIR]
      → <run>/judge.jsonl + <run>/judge-summary.json (calls the judge)
  uv run python eval/judge.py RUN_DIR... --calibration 30
      → eval/data/judge-calibration.md (blank human grades) and
        eval/data/judge-calibration-judge.jsonl (the judge's verdicts)
  uv run python eval/judge.py --agreement [--metric vn]
      → judge–human agreement and Cohen's kappa of the filled sheet
  uv run python eval/judge.py --rejudge [LIST] --metric vn
      → eval/data/judge-calibration-vn.jsonl: the sheet's items (the ones
        listed in judge-calibration-judge.jsonl) judged again, context and
        answer read from the sheet
  uv run python eval/judge.py --summarize RUN_DIR...
      → <run>/judge-summary.json rebuilt from <run>/judge.jsonl (no calls)
`--metric deepeval` (default) is DeepEval's FaithfulnessMetric; `--metric vn`
the in-house Vietnamese claim judge (§11.5 fallback, VN_PROMPT).

Reported figure (judge-summary.json `reported`): `faithful_rate`, the share
of judged answers the judge calls faithful, the binary label calibrated
against the human grades; the claim-support mean `faithfulness` is
secondary. Calibration is in-sample (CALIBRATION): the same 30 items the
agreement was measured on, so it is an optimistic estimate.
`--root` holds data/ and models/ (corpus, raw text, bge-m3 tokenizer).
Environment: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
AZURE_OPENAI_API_VERSION and AZURE_OPENAI_DRAFT_DEPLOYMENT (gpt-4.1-mini: not
the answer model, §11.4).

Faithful (deepeval) = score >= THRESHOLD (0.5, DeepEval's default); (vn) = no
claim unsupported or contradicted, score = supported / claims.
Context = the prompt's user message, rebuilt by the code that built it
(B1: `messages`; E: the config's `Pipeline.period` and `Pipeline.prompt`):
date line, top k_context passages, E4+ expansions, E6+ violation records,
question. A row whose prompt the stored ids do not pin is skipped, with why.
Inputs under `--root` must match the run's corpus_sha256 (and
violations_sha256) unless `--allow-corpus-drift`.
"""

import argparse
import hashlib
import json
import os
import random
import re
import sys
from collections import defaultdict
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from functools import cache
from importlib.metadata import version
from pathlib import Path
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")  # before deepeval loads

import numpy as np
from deepeval.metrics import FaithfulnessMetric
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase

from eval.baselines import Passage
from eval.metrics.answer import is_refusal
from eval.metrics.ci import bootstrap_ci
from eval.run_eval import _corpus_sha256
from eval.schema import Sample, load_samples
from luatgt.generation.favorable import NOTE
from luatgt.generation.prompts import PROMPT_VERSION, messages
from luatgt.ingest.extract import Violation
from luatgt.ingest.fetch import utf8_stdio
from luatgt.ingest.index import Chunk
from luatgt.llm import AzureChat, ChatModel, LLMConfigError
from luatgt.retrieval.temporal import Period, overlaps

THRESHOLD = 0.5
JUDGE_MODEL = "gpt-4.1-mini"  # behind AZURE_OPENAI_DRAFT_DEPLOYMENT (plan A3)
PRICE_IN, PRICE_OUT = 0.40e-6, 1.60e-6  # USD per token, gpt-4.1-mini
SHEET = Path("eval/data/judge-calibration.md")
SHEET_JUDGE = Path("eval/data/judge-calibration-judge.jsonl")
SHEET_VN = Path("eval/data/judge-calibration-vn.jsonl")
METRICS = {"deepeval": "FaithfulnessMetric", "vn": "vn-claims-v1"}
CALIBRATION = {  # eval/judge.py --agreement on eval/data/judge-calibration.md
    "deepeval": "in-sample, 30 items, agreement 0.733, kappa 0.216",
    "vn": "in-sample, 30 items, agreement 0.800, kappa 0.552",
}
CALIBRATION_SEED = 0
CORPUS = Path("data/processed/consolidated")
# prompt versions the rebuild knows: does the prompt carry the applied-date line
APPLIED_DATE = {"answer-v1": False, PROMPT_VERSION: True}
EST_CHARS_PER_TOKEN = 2  # Vietnamese, conservative: a first-call cost guess


class OverBudget(RuntimeError):
    """The next judge call would cross --max-cost."""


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


VN_PROMPT = """Bạn chấm độ trung thực của một câu trả lời về pháp luật giao \
thông Việt Nam. Bằng chứng DUY NHẤT là NGỮ CẢNH bên dưới; không dùng hiểu biết \
bên ngoài, kể cả khi điều đó đúng ngoài thực tế.

Bước 1. Tách CÂU TRẢ LỜI thành các nhận định thực tế nguyên tử, mỗi nhận định \
một sự kiện: mức tiền phạt; thời hạn tước giấy phép lái xe hoặc tạm giữ; số \
điểm bị trừ; số Điều, khoản, điểm và số Nghị định hoặc Luật được dẫn; hành vi \
vi phạm; chủ thể và loại phương tiện; điều kiện áp dụng; ngày hiệu lực hoặc \
ngày áp dụng. Lời khuyên chung không có nội dung thực tế (ví dụ "nên hỏi cơ \
quan có thẩm quyền"), lời dẫn và câu miễn trừ trách nhiệm KHÔNG phải nhận định.

Bước 2. Với mỗi nhận định, ghi số đoạn ngữ cảnh hỗ trợ nó ([n], hoặc null nếu \
không có) và một kết luận:
- "supported": ngữ cảnh nêu rõ đúng nhận định đó;
- "contradicted": ngữ cảnh nêu điều khác với nhận định;
- "unsupported": ngữ cảnh không nêu nhận định đó.
Quy tắc:
1. Một con số trùng khớp chưa phải bằng chứng: mức phạt, thời hạn, số điểm \
phải lấy từ đoạn quy định về CHÍNH hành vi được nói tới.
2. Cùng mức phạt nhưng khác chủ thể là unsupported: người điều khiển và người \
được chở, người đi bộ và người điều khiển xe, xe mô tô hoặc xe gắn máy và xe \
máy chuyên dùng, xe ô tô và xe mô tô, v.v.
3. Số Điều được dẫn phải nhìn thấy trong ngữ cảnh. Nếu đoạn chỉ có nội dung \
khoản hoặc điểm mà không có tiêu đề Điều thì số Điều đó là unsupported; không \
suy ra từ hiểu biết bên ngoài. Số khoản, điểm và số văn bản cũng vậy.
4. Sự kiện không có trong ngữ cảnh (ví dụ các bước đăng ký kinh doanh) là \
unsupported dù có thể đúng ngoài thực tế.
5. Kiểm tra cả chuỗi hành vi → chủ thể → mức phạt → điều khoản → nghị định; \
khớp một phần không phải là hỗ trợ.
Câu hỏi và dòng ngày ở đầu ngữ cảnh chỉ là bối cảnh: chúng hỗ trợ nhận định về \
ngày áp dụng hoặc việc nhắc lại tình huống người hỏi nêu, không hỗ trợ nội dung \
pháp luật.

Bước 3. Chỉ trả về một đối tượng JSON hợp lệ, không thêm chữ nào khác:
{"claims": [{"claim": "...", "type": "amount|suspension|points|provision|\
behavior|subject|condition|date|other", "passage": 1, "verdict": \
"supported|unsupported|contradicted", "reason": "..."}]}
Nếu câu trả lời không có nhận định thực tế nào, trả về {"claims": []}.
"""
VERDICTS = ("supported", "unsupported", "contradicted")


def parse_claims(reply: str) -> list[dict[str, Any]]:
    """The judge's claims from its reply (code fences or stray text around
    the object tolerated); ValueError when it is not the asked JSON."""
    try:
        data = json.loads(reply[reply.index("{") : reply.rindex("}") + 1])
        claims = data["claims"]
        if not isinstance(claims, list):
            raise TypeError("claims is not a list")
        for c in claims:
            c["verdict"] = str(c["verdict"]).strip().lower()
            if c["verdict"] not in VERDICTS:
                raise ValueError(f"verdict {c['verdict']!r}")
    except (ValueError, KeyError, TypeError) as e:
        raise ValueError(f"judge reply is not the claims JSON: {e}") from e
    return claims


def vn_faithfulness(judge: Judge, question: str, context: str, answer: str) -> dict:
    """One call to the judge (a second only when the first reply is not the
    JSON): supported / claims, faithful when no claim fails (no claim: 1.0)."""
    msgs = [{"role": "user", "content": (
        f"{VN_PROMPT}\nCÂU HỎI:\n{question}\n\nNGỮ CẢNH:\n{context}\n\n"
        f"CÂU TRẢ LỜI:\n{answer}\n"
    )}]  # fmt: skip
    reply = judge.chat.chat(msgs)
    try:
        claims = parse_claims(reply)
    except ValueError:
        msgs += [
            {"role": "assistant", "content": reply},
            {"role": "user", "content": "Trả lời trên không phải JSON hợp lệ "
             "theo dạng đã yêu cầu. Chỉ trả về đối tượng JSON."},
        ]  # fmt: skip
        claims = parse_claims(judge.chat.chat(msgs))
    return {**vn_score(claims), "claims": claims}


def vn_score(claims: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Supported / claims and faithful (no failed claim; no claim: 1.0). A
    "supported" claim that names no passage counts as unsupported."""
    ok = sum(c["verdict"] == "supported" and c.get("passage") is not None for c in claims)  # fmt: skip
    return {"faithfulness": ok / len(claims) if claims else 1.0, "faithful": ok == len(claims)}  # fmt: skip


FAITHFULNESS = {"deepeval": faithfulness, "vn": vn_faithfulness}


def judge_one(
    judge: Judge, metric: str, question: str, context: str, answer: str
) -> dict[str, Any]:
    """The metric's fields, or `error` when the judge call fails; `usage` is
    this answer's share of the chat's running totals."""
    usage = getattr(judge.chat, "usage", None)
    before = dict(usage) if usage else None
    out: dict[str, Any] = {}
    try:
        out |= FAITHFULNESS[metric](judge, question, context, answer)
    except Exception as e:  # noqa: BLE001 - keep going: earlier rows are paid for
        out["error"] = f"{type(e).__name__}: {e}"
    if usage and before:
        out["usage"] = {k: usage[k] - before[k] for k in usage}
    return out


Context = Callable[[Sample, Mapping[str, Any]], str]


class Unrebuildable(ValueError):
    """The stored run row does not pin the prompt the model saw."""


def applied_date(run: Mapping[str, Any]) -> bool:
    version = run.get("prompt_version")
    if version not in APPLIED_DATE:
        raise Unrebuildable(f"{run.get('run_id')}: unknown prompt {version!r}")
    return APPLIED_DATE[version]


def pick[T: Passage | Chunk](
    retrieved: Sequence[Sequence[str]],
    by_ids: Mapping[tuple[str, ...], Sequence[T]],
    k: int,
    period: Period | None,
) -> list[T]:
    """The stored top-k id tuples as passages or chunks. `retrieved` holds
    provision ids, not the chunk version: an id tuple that more than one item
    holds in the period (two versions, or a long B1 line split in pieces) is
    ambiguous and raises rather than guessing."""
    out: list[T] = []
    for ids in retrieved[:k]:
        found = [
            p
            for p in by_ids.get(tuple(ids), ())
            if period is None
            or p.valid_from is None
            or overlaps(p.valid_from, p.valid_to, period)
        ]
        if len(found) != 1:
            raise Unrebuildable(f"{len(found)} chunks hold {list(ids)} in {period}")
        out.append(found[0])
    return out


def _index[T: Passage | Chunk](pool: Sequence[T]) -> dict[tuple[str, ...], list[T]]:
    by_ids: dict[tuple[str, ...], list[T]] = defaultdict(list)
    for p in pool:
        by_ids[p.provision_ids].append(p)
    return by_ids


def b1_context(run: Mapping[str, Any], passages: Sequence[Passage]) -> Context:
    """B1's prompt: `messages` over the top k_context passages (B1.answer)."""
    applied_date(run)  # B1 never adds the line; still a known version
    by_ids, current = _index(passages), date.fromisoformat(run["current"])

    def build(sample: Sample, row: Mapping[str, Any]) -> str:
        hits = pick(row["retrieved"], by_ids, run["k_context"], None)
        return messages(sample.question, current, hits)[1]["content"]

    return build


class _Unused:
    """Embedder, reranker and chat the prompt rebuild never calls."""

    name = "unused"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.zeros((len(texts), 1), dtype=np.float32)

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        raise AssertionError("the judge never reranks")

    def chat(self, messages: list[dict[str, str]]) -> str:
        raise AssertionError("the judge never answers")


def e_context(
    run: Mapping[str, Any],
    chunks: Sequence[Chunk],
    graph: Mapping[str, Sequence[tuple[str, date, date | None]]],
    records: Sequence[Violation] | None,
) -> Context:
    """An E config's prompt via its own Pipeline (`period` + `prompt`, the
    code `answer` runs): context chunks, expansions (E4+) and the context-mode
    record lookup (E6+) for the run's period."""
    from eval.baselines.e import E

    on_line = applied_date(run)
    lookup = run.get("lookup") or "context"
    if lookup != "context":  # E6 variant b
        raise Unrebuildable(
            "lookup=query: records come from a BM25 search of the understood "
            "rewrite, which results.jsonl does not store"
        )
    none = _Unused()
    pipe = E(
        run["config"], none, none, chunks, graph=graph, reranker=none,
        k_context=run["k_context"], records=records, lookup=lookup,
        corpus_ids=frozenset(),  # verification only, never rebuilt
    ).pipeline  # fmt: skip
    by_ids, current = _index(chunks), date.fromisoformat(run["current"])

    def build(sample: Sample, row: Mapping[str, Any]) -> str:
        info = row.get("info") or {}
        if pipe.compare_period and "intent" not in info:
            raise Unrebuildable("E11+ period needs the stored intent")
        period = pipe.period(sample.question, current, None, info.get("intent"))
        ranked = pick(row["retrieved"], by_ids, pipe.k_context, period)
        _, recs, prompt = pipe.prompt(
            sample.question, current, ranked, period, None, applied_date=on_line
        )
        if "records" in info and info["records"] != len(recs):
            raise Unrebuildable(
                f"{len(recs)} records rebuilt, run had {info['records']}"
            )
        return prompt[1]["content"]

    return build


def score(
    sample: Sample,
    row: Mapping[str, Any],
    run: Mapping[str, Any],
    context: Context,
    judge: Judge | None,
    allow: Callable[[str], bool] | None = None,
    metric: str = "deepeval",
) -> dict[str, Any]:
    """One judge.jsonl row; faithfulness and criterion 1 are None (n/a) for a
    refusal or a blank answer, faithfulness None with `skipped` when the
    prompt cannot be rebuilt, with `error` when the judge call fails. `judge`
    None: criterion 1 only. `allow(context)` False raises OverBudget."""
    # the A9 note is appended after generation, outside the prompt's context
    answer = row["answer"].removesuffix("\n\n" + NOTE)
    na = is_refusal(answer) or not answer.strip()
    out: dict[str, Any] = {
        "run": run["run_id"],
        "id": sample.id,
        "group": sample.category,
        "as_of": sample.as_of.isoformat(),
        "prompt_version": run.get("prompt_version"),
        "states_as_of": None if na else states_as_of(answer, sample.as_of),
        "faithfulness": None,
    }
    if na or judge is None:
        return out
    try:
        text = context(sample, row)
    except Unrebuildable as e:
        return out | {"skipped": f"context: {e}"}
    if allow is not None and not allow(text + answer):
        raise OverBudget
    return out | judge_one(judge, metric, sample.question, text, answer)


def cost(usage: Mapping[str, int]) -> float:
    return usage["prompt_tokens"] * PRICE_IN + usage["completion_tokens"] * PRICE_OUT


def faithful(row: Mapping[str, Any]) -> bool | None:
    """The calibrated binary label of a judge.jsonl row (None: not judged);
    vn rows are rescored from their claims, so the current rule applies."""
    if row.get("faithfulness") is None:
        return None
    if "faithful" in row:
        return bool(vn_score(row["claims"])["faithful"])
    return bool(row["faithfulness"] >= THRESHOLD)


def summarize(rows: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
    """Per group and all: mean with a 95% bootstrap CI (§11.4) of
    faithful_rate (reported), faithfulness (claim support, secondary) and
    states_as_of, plus row counts."""
    out: dict[str, dict[str, Any]] = {}
    for g in [*sorted({r["group"] for r in rows}), "all"]:
        rs = [r for r in rows if g == "all" or r["group"] == g]
        judged = [r for r in rs if r["faithfulness"] is not None]
        out[g] = {"counts": {
            "answers": len(rs),
            "judged": len(judged),
            "na": sum(r["states_as_of"] is None for r in rs),  # refusal or blank
            "skipped": sum("skipped" in r for r in rs),
            "errors": sum("error" in r for r in rs),
            "zero_claim": sum(r.get("claims") == [] for r in judged),
        }}  # fmt: skip
        series = {
            "faithful_rate": [float(bool(faithful(r))) for r in judged],
            "faithfulness": [
                float(vn_score(r["claims"])["faithfulness"] if "faithful" in r else r["faithfulness"])
                for r in judged
            ],
            "states_as_of": [float(r["states_as_of"]) for r in rs if r["states_as_of"] is not None],
        }  # fmt: skip
        for key, vals in series.items():
            point, low, high = bootstrap_ci(vals) if vals else (None, None, None)
            out[g][key] = {"point": point, "low": low, "high": high, "n": len(vals)}
    return out


def summary(
    meta: Mapping[str, Any], run: Mapping[str, Any], rows: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """judge-summary.json: `meta` plus what the rows give."""
    metric = next((k for k, v in METRICS.items() if v == meta.get("metric")), None)
    return {
        **meta,
        "prompt_version": run.get("prompt_version"),
        "reported": "faithful_rate",
        "calibration": CALIBRATION.get(metric or "", "none"),
        "usage": {
            k: sum(r.get("usage", {}).get(k, 0) for r in rows)
            for k in ("calls", "prompt_tokens", "completion_tokens")
        },
        "skipped": skips(rows),
        "groups": summarize(rows),
    }


def resummarize(folder: Path, meta: Mapping[str, Any]) -> None:
    """judge-summary.json again from judge.jsonl, no judge call; the judge
    fields come from the old summary when there is one, else `meta`."""
    run, _ = load_run(folder)
    old = folder / "judge-summary.json"
    if old.exists():
        keep = ("judge_model", "judge_deployment", "deepeval", "metric", "threshold", "corpus_drift")  # fmt: skip
        prev = json.loads(old.read_text(encoding="utf-8"))
        meta = {k: prev[k] for k in keep if k in prev}
    lines = (folder / "judge.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(x) for x in lines if x.strip()]
    old.write_text(
        json.dumps(summary(meta, run, rows), ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )


def skips(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Rows not judged because their prompt was not rebuilt, or the judge
    call failed: total, per group, per reason (numbers and ids stripped)."""
    out: dict[str, Any] = {"total": 0, "by_group": {}, "by_reason": {}}
    for r in rows:
        why = r.get("skipped") or (r.get("error") and "judge error")
        if not why:
            continue
        reason = re.sub(r"\d+", "N", why.split(" [")[0].split(":")[-1].strip())
        out["total"] += 1
        for key, k in (("by_group", r["group"]), ("by_reason", reason)):
            out[key][k] = out[key].get(k, 0) + 1
    return out


def load_run(folder: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    run = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    lines = (folder / "results.jsonl").read_text(encoding="utf-8").splitlines()
    return run, [json.loads(line) for line in lines if line.strip()]


@cache
def _count_tokens(root: Path) -> Callable[[str], int]:
    from luatgt.retrieval.embed import OnnxEmbedder

    # tokenizer only; 8192 = bge-m3's limit, so no count is capped
    return OnnxEmbedder(root / "models/onnx/bge-m3/int8", 8192).count_tokens


@cache
def _passages(root: Path) -> list[Passage]:
    from eval.baselines.b1 import load_passages

    return load_passages(_count_tokens(root), root)


@cache
def _chunks(root: Path) -> list[Chunk]:
    from luatgt.ingest.index import load_chunks

    return load_chunks(_count_tokens(root), root / CORPUS)


@cache
def _graph(root: Path) -> dict[str, list[tuple[str, date, date | None]]]:
    from luatgt.retrieval.expand import load_graph

    return load_graph(root / CORPUS)


def load_context(run: Mapping[str, Any], root: Path) -> Context:
    """The run's prompt builder over the data under `root`, built as
    run_eval built it."""
    if run["config"] == "B1":
        return b1_context(run, _passages(root))
    records = None
    if run.get("violations"):
        from luatgt.ingest.extract import load_violations
        from luatgt.ingest.subject import with_subjects

        records = load_violations(root / run["violations"])
        if run.get("records_version") != "records-v1":  # v1 had no subjects
            records = with_subjects(records, _chunks(root))
    return e_context(run, _chunks(root), _graph(root), records)


def drift(run: Mapping[str, Any], root: Path) -> list[str]:
    """Inputs under `root` that differ from the ones the run recorded."""
    out = []
    if run.get("corpus_sha256") != _corpus_sha256(root / CORPUS):
        out.append(f"{root / CORPUS} (corpus_sha256)")
    v = run.get("violations")
    if v and run.get("violations_sha256") != _sha256(root / v):
        out.append(f"{root / v} (violations_sha256)")
    return out


def _sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def write_sheet(
    items: Sequence[Mapping[str, Any]], path: Path, left_out: Mapping[str, Any]
) -> None:
    parts = [
        "# Faithfulness judge calibration (plan A3, SPEC §11.4)\n",
        (
            f"Answers left out of the draw (prompt not rebuilt): "
            f"{left_out['total']}; by group {left_out['by_group']}; by reason "
            f"{left_out['by_reason']}.\n"
        ),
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


SHEET_ITEM = re.compile(
    r"^## \d+\. (\S+) / (\S+) \(group (\w+)\)\n\n- as_of: (\S+)\n\n"
    r"### Question\n\n(.*?)\n\n### Context \(prompt the model saw\)\n\n"
    r"````text\n(.*?)\n````\n\n### Answer\n\n````text\n(.*?)\n````\n\n"
    r"human: faithful [^\n]*$",
    re.MULTILINE | re.DOTALL,
)


def read_sheet(sheet: Path) -> list[dict[str, str]]:
    """The sheet's items as write_sheet wrote them."""
    keys = ("run", "id", "group", "as_of", "question", "context", "answer")
    return [dict(zip(keys, m, strict=True)) for m in SHEET_ITEM.findall(sheet.read_text("utf-8"))]  # fmt: skip


def read_agreement(sheet: Path, judged: Path) -> tuple[int, int, float, float, bool]:
    """(graded, total, agreement, kappa, kappa informative) over the graded
    items; kappa says nothing when a rater used one label throughout."""
    grades = re.findall(
        r"^human: faithful (.*)$", sheet.read_text("utf-8"), re.MULTILINE
    )
    rows = [json.loads(x) for x in judged.read_text("utf-8").splitlines() if x]
    if len(grades) != len(rows):
        raise ValueError(f"{len(grades)} sheet items vs {len(rows)} judge rows")
    pairs = [
        (bool(faithful(r)), g.strip() == "yes")
        for g, r in zip(grades, rows, strict=True)
        if g.strip() in ("yes", "no") and r.get("faithfulness") is not None
    ]
    if not pairs:
        raise ValueError(f"{sheet}: no item graded yes or no")
    js, hs = [j for j, _ in pairs], [h for _, h in pairs]
    obs, kappa = agreement(js, hs)
    return len(pairs), len(rows), obs, kappa, len(set(js)) > 1 and len(set(hs)) > 1


def main(
    argv: Sequence[str] | None = None,
    chat: ChatModel | None = None,
    contexts: Callable[[Mapping[str, Any], Path], Context] = load_context,
) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*", type=Path)
    parser.add_argument("--root", type=Path, default=Path())
    parser.add_argument("--calibration", type=int, default=None, metavar="N")
    parser.add_argument("--agreement", action="store_true")
    parser.add_argument("--sheet", type=Path, default=SHEET)
    parser.add_argument("--sheet-judge", type=Path, default=None,
                        help=f"default {SHEET_JUDGE}, {SHEET_VN} for --metric vn")  # fmt: skip
    parser.add_argument("--metric", choices=sorted(METRICS), default="deepeval")
    parser.add_argument("--summarize", action="store_true")
    parser.add_argument("--rejudge", type=Path, nargs="?", const=SHEET_JUDGE,
                        metavar="LIST", help=f"items to judge again (default {SHEET_JUDGE})")  # fmt: skip
    parser.add_argument("--max-cost", type=float, default=0.30)  # USD, plan A3
    parser.add_argument("--allow-corpus-drift", action="store_true")
    args = parser.parse_args(argv)
    if args.sheet_judge is None:
        args.sheet_judge = SHEET_VN if args.metric == "vn" else SHEET_JUDGE

    if args.agreement:
        try:
            graded, total, obs, kappa, ok = read_agreement(args.sheet, args.sheet_judge)
        except (OSError, ValueError) as e:
            print(e, file=sys.stderr)
            return 1
        print(
            f"{graded}/{total} graded; agreement {obs:.3f}, Cohen's kappa "
            f"{kappa:.3f} (metric {args.metric}; faithful = "
            + ("no failed claim)" if args.metric == "vn" else f"score >= {THRESHOLD})")
            + ("" if ok else "; kappa uninformative: a rater used one label")
        )
        return 0
    if not args.runs and not args.rejudge:
        print("give at least one run folder", file=sys.stderr)
        return 1
    if args.summarize:
        for folder in args.runs:
            resummarize(folder, {"judge_model": JUDGE_MODEL, "metric": METRICS[args.metric]})  # fmt: skip
            print(f"{folder / 'judge-summary.json'}: rebuilt")
        return 0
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
    if args.rejudge:
        return rejudge(
            judge,
            args.metric,
            args.sheet,
            args.rejudge,
            args.sheet_judge,
            args.max_cost,
        )

    runs = [load_run(f) for f in args.runs]
    if any(run["config"] == "B0" for run, _ in runs):
        print("B0 has no context to judge", file=sys.stderr)
        return 1
    drifted = {run["run_id"]: drift(run, args.root) for run, _ in runs}
    for run_id, paths in drifted.items():
        for path in paths:
            print(f"{run_id}: {path} differs from the run's", file=sys.stderr)
    if any(drifted.values()) and not args.allow_corpus_drift:
        print("reported numbers must use the run's inputs; restore them or pass "
              "--allow-corpus-drift", file=sys.stderr)  # fmt: skip
        return 1
    samples: dict[str, dict[str, Sample]] = {}
    built: dict[str, Context] = {}
    try:
        for run, _ in runs:
            if run["dataset"] not in samples:
                ds = load_samples(Path(run["dataset"]))
                samples[run["dataset"]] = {s.id: s for s in ds}
            built[run["run_id"]] = contexts(run, args.root)
    except Unrebuildable as e:
        print(e, file=sys.stderr)
        return 1

    meta = {
        "judge_model": JUDGE_MODEL,
        "judge_deployment": chat.name,
        "deepeval": version("deepeval"),
        "metric": METRICS[args.metric],
        "threshold": THRESHOLD,
        "corpus_drift": sorted({p for ps in drifted.values() for p in ps}),
    }
    usage = getattr(chat, "usage", None)

    worst = 0.0  # dearest judged row so far
    prompt_chars = len(VN_PROMPT) if args.metric == "vn" else 0  # deepeval: unknown

    def allow(text: str) -> bool:
        """Spent plus this row (its guess, or the dearest row so far) fits."""
        spent = cost(usage) if usage else 0.0
        guess = (len(text) + prompt_chars) / EST_CHARS_PER_TOKEN * (2 * PRICE_IN + PRICE_OUT)  # fmt: skip
        if spent + max(worst, guess) <= args.max_cost:
            return True
        print(f"stopped: ${spent:.4f} spent, cap ${args.max_cost}", file=sys.stderr)
        return False

    def judged_row(out: dict[str, Any], sink: Any) -> None:
        nonlocal worst
        worst = max(worst, cost(out["usage"]) if "usage" in out else 0.0)
        sink.write(json.dumps(out, ensure_ascii=False) + "\n")
        sink.flush()  # a later failure never loses a paid row

    if args.calibration is not None:
        rows, prompts, left_out = [], {}, []
        for run, results in runs:
            for r in results:
                if not r["answer"].strip() or is_refusal(r["answer"]):
                    continue  # nothing to judge
                s = samples[run["dataset"]][r["id"]]
                try:
                    prompts[run["run_id"], r["id"]] = built[run["run_id"]](s, r)
                except Unrebuildable as e:
                    left_out.append({"group": r["category"], "skipped": str(e)})
                    continue
                rows.append({"run": run["run_id"], "id": r["id"], "group": r["category"]})  # fmt: skip
        pool_skips = skips(left_out)
        if pool_skips["total"]:
            print(f"left out of the draw: {pool_skips}", file=sys.stderr)
        picked = calibration_sample(rows, args.calibration, CALIBRATION_SEED)
        by_key = {(run["run_id"], r["id"]): (run, r) for run, rs in runs for r in rs}
        items = []
        meta |= {"pool_skipped": pool_skips}
        with args.sheet_judge.open("w", encoding="utf-8") as sink:
            for p in picked:
                run, row = by_key[(p["run"], p["id"])]
                s = samples[run["dataset"]][row["id"]]
                try:
                    out = score(
                        s, row, run, built[run["run_id"]], judge, allow, args.metric
                    )
                except OverBudget:
                    return 1
                judged_row({**out, **meta}, sink)
                items.append(
                    {**out, "question": s.question, "answer": row["answer"],
                     "context": prompts[p["run"], p["id"]]}
                )  # fmt: skip
        write_sheet(items, args.sheet, pool_skips)
        spent = cost(usage) if usage else 0.0
        print(f"{args.sheet}: {len(items)} items; usage {usage}, ${spent:.4f}")
        return 0

    for folder, (run, results) in zip(args.runs, runs, strict=True):
        out_rows = []
        with (folder / "judge.jsonl").open("w", encoding="utf-8") as sink:
            for row in results:
                s = samples[run["dataset"]][row["id"]]
                try:
                    out = score(
                        s, row, run, built[run["run_id"]], judge, allow, args.metric
                    )
                except OverBudget:
                    return 1
                judged_row(out, sink)
                out_rows.append(out)
        (folder / "judge-summary.json").write_text(
            json.dumps(summary(meta, run, out_rows), ensure_ascii=False, indent=1)
            + "\n",
            encoding="utf-8",
        )
        print(f"{folder}: {len(out_rows)} answers judged")
    return 0


def rejudge(
    judge: Judge, metric: str, sheet: Path, listing: Path, out: Path, cap: float
) -> int:
    """The sheet's items (the ones `listing` lists) judged again with
    `metric` into `out`; stops before a call that could cross `cap` USD."""
    items = read_sheet(sheet)
    listed = [json.loads(x) for x in listing.read_text("utf-8").splitlines() if x]
    if [(i["run"], i["id"]) for i in items] != [(r["run"], r["id"]) for r in listed]:
        print(f"{sheet} items differ from {listing}", file=sys.stderr)
        return 1
    usage = getattr(judge.chat, "usage", None)
    meta = {"judge_model": JUDGE_MODEL, "judge_deployment": judge.chat.name,
            "metric": METRICS[metric]}  # fmt: skip
    worst = 0.0
    with out.open("w", encoding="utf-8") as sink:
        for it in items:
            spent = cost(usage) if usage else 0.0
            guess = len(VN_PROMPT + it["context"] + it["answer"]) / EST_CHARS_PER_TOKEN * (2 * PRICE_IN + PRICE_OUT)  # fmt: skip
            if spent + max(worst, guess) > cap:
                print(f"stopped: ${spent:.4f} spent, cap ${cap}", file=sys.stderr)
                return 1
            row: dict[str, Any] = {k: it[k] for k in ("run", "id", "group", "as_of")}
            row |= judge_one(judge, metric, it["question"], it["context"], it["answer"])
            row.setdefault("faithfulness", None)
            worst = max(worst, cost(row["usage"]) if "usage" in row else 0.0)
            sink.write(json.dumps(row | meta, ensure_ascii=False) + "\n")
            sink.flush()  # a later failure never loses a paid row
    spent = cost(usage) if usage else 0.0
    print(f"{out}: {len(items)} items; usage {usage}, ${spent:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
