"""Whole-system eval with the agent (plan m9a step 6; SPEC §11.6, §17.7).
Usage: uv run --env-file .env python eval/run_agent_eval.py --config A41|AMINI|AHYB
  --split dev|test [--repeat N] [--ids ID ...] [--max-cost USD]
  [--no-prefill-date] [--no-force-finish] [--steps N] [--allow-test-rerun] [--onnx int8]
Each question goes through the router (`qu-v2`) as `/api/ask` does: routed
intents run the agent, the rest the E12 fast path with the same query. The
run folder has the `run_eval` shape (`compare.py` pairs it with E12 / E11);
`info` per row adds the route, steps, stage times, cost and failure class.
Environment: AZURE_OPENAI_* as in eval; ANSWER_DEPLOYMENT = gpt-4.1 (router,
fast path, A41, the AHYB writer), DRAFT_DEPLOYMENT = gpt-4.1-mini.
"""

import argparse
import hashlib
import json
import os
import re
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.baselines import Answer
from eval.metrics.agent import (
    TOTAL_KEYS,
    consistency,
    evidence_recall,
    failure_class,
    period_gaps,
    stage_times,
    total_correct,
)
from eval.report import summarize, write_report
from eval.run_eval import (
    RESAMPLES,
    SEED,
    Result,
    _corpus_sha256,
    _dirty,
    _git,
    _tested_before,
    score,
)
from eval.schema import DatasetError, Sample, load_samples
from eval.validate_dataset import load_corpus
from luatgt.generation.generate import Generated, Pipeline, passage
from luatgt.ingest.fetch import utf8_stdio

if TYPE_CHECKING:
    from luatgt.agent.loop import Agent, AgentResult

CONFIGS: dict[str, tuple[str, str | None]] = {  # driver, writer (plan Interface)
    "A41": ("answer", None),
    "AMINI": ("draft", None),
    "AHYB": ("draft", "answer"),
}
DEPLOYMENT_ENV = {
    "answer": "AZURE_OPENAI_ANSWER_DEPLOYMENT",
    "draft": "AZURE_OPENAI_DRAFT_DEPLOYMENT",
}
# USD per token (input, cached input, output): list prices of the models the
# roles name (gpt-4.1, gpt-4.1-mini); an estimate, the Azure bill is the truth
PRICES = {"answer": (2.00e-6, 0.50e-6, 8.00e-6), "draft": (0.40e-6, 0.10e-6, 1.60e-6)}
EST_USD_PER_QUESTION = {"A41": 0.040, "AMINI": 0.010, "AHYB": 0.020}  # smoke-based
K_RETRIEVE = 10
CACHES = Path("data/processed")  # --caches: a copy per process run side by side
_VIOL = re.compile(r"viol:([^@\"\s]+)@")
_PIDS = re.compile(r"\"provision_ids?\":\s*(\[[^\]]*\]|\"[^\"]*\")")


def seen_provisions(messages: Sequence[Mapping[str, Any]]) -> list[str]:
    """Provision ids any tool result showed the model, in order (evidence)."""
    out: list[str] = []
    for m in messages:
        if m.get("role") != "tool":
            continue
        text = str(m.get("content") or "")
        out += _VIOL.findall(text)
        for raw in _PIDS.findall(text):
            value = json.loads(raw)
            out += value if isinstance(value, list) else [value]
    return list(dict.fromkeys(out))


def step_cost(result: "AgentResult", roles: Mapping[str, str]) -> float:
    """USD of the agent's LLM calls, priced per model by its steps' tokens;
    cached tokens are shared out by prompt tokens (the loop sums them)."""
    llm = [s for s in result.steps if s.kind == "llm"]
    prompt = sum(s.prompt_tokens for s in llm) or 1
    cached_share = result.usage.get("cached_tokens", 0) / prompt
    usd = 0.0
    for s in llm:
        inp, cached, out = PRICES[roles.get(s.name, "answer")]
        hit = s.prompt_tokens * cached_share
        usd += (s.prompt_tokens - hit) * inp + hit * cached + s.completion_tokens * out
    return usd


def chat_cost(before: Mapping[str, int], after: Mapping[str, int]) -> float:
    inp, _, out = PRICES["answer"]
    return (after["prompt_tokens"] - before["prompt_tokens"]) * inp + (
        after["completion_tokens"] - before["completion_tokens"]
    ) * out


def _hits(gen: Generated | None) -> tuple[Any, ...]:
    return tuple(passage(c) for c in gen.ranked[:K_RETRIEVE]) if gen else ()


@dataclass
class AgentSystem:
    """`/api/ask` as an eval answerer: router, then agent or fast path."""

    name: str
    pipeline: Pipeline
    agent: "Agent"
    roles: Mapping[str, str]  # model name -> price role

    def answer(self, sample: Sample, current: date) -> Answer:
        from luatgt.retrieval import query_understanding as qu

        chat = self.pipeline.understand_chat
        assert chat is not None, "the E12 pipeline understands questions"
        usage = getattr(chat, "usage", None)
        before = dict(usage) if usage else None
        query = qu.understand(chat, sample.question)
        info: dict[str, Any] = {"intent": query.intent}
        if query.intent not in qu.ROUTED:
            gen = self.pipeline.answer(sample.question, current, query=query)
            info |= {"route": "fast", "refusal": gen.refusal}
            if before is not None and usage is not None:
                info["usd"] = round(chat_cost(before, usage), 6)
            return Answer(gen.text, _hits(gen), info)

        def fallback(q: str, c: date, a: date | None) -> Generated:
            got: Generated = self.pipeline.for_agent.answer(q, c, as_of=a, query=query)
            return got

        message = [{"role": "user", "content": sample.question}]
        try:
            res = self.agent.run(
                message, current, None, fallback=fallback,
                comparison=query.intent == qu.COMPARE,
            )  # fmt: skip
        except Exception as exc:  # noqa: BLE001 - an infra error is a failed trial
            info |= {"route": "agent", "infra_error": f"{type(exc).__name__}: {exc}"}
            return Answer("", (), info)
        info |= agent_info(sample, res, self.roles)
        if before is not None and usage is not None:
            info["usd"] = round(info["usd"] + chat_cost(before, usage), 6)
        return Answer(res.text, _hits(res.fallback), info)

    def billed_usd(self) -> float:
        """USD actually billed so far: the inner models' usage counters, which
        a cache hit does not move (cached prompt tokens priced in full: an
        upper bound, fit for a cost cap)."""
        models = [
            (self.pipeline.understand_chat, "answer"),
            (getattr(self.agent, "driver", None), None),
            (getattr(self.agent, "writer", None), None),
        ]
        usd = 0.0
        for m, role in models:
            usage = getattr(m, "usage", None)
            if not usage:
                continue
            inp, _, out = PRICES[role or self.roles.get(m.name, "answer")]  # type: ignore[union-attr]
            usd += usage["prompt_tokens"] * inp + usage["completion_tokens"] * out
        return usd


def _infra_error(res: "AgentResult") -> str | None:
    """The model or a tool's backend failed: the trial says nothing about the
    configuration, even when the agent went on and answered."""
    from luatgt.agent.tools import INTERNAL_ERROR

    if res.fallback_reason == "llm_error":
        return "llm_error"
    broken = any(
        m.get("role") == "tool" and INTERNAL_ERROR in str(m.get("content") or "")
        for m in res.messages
    )
    return "tool_error" if broken else None


def agent_info(
    sample: Sample, res: "AgentResult", roles: Mapping[str, str]
) -> dict[str, Any]:
    seen = seen_provisions(res.messages)
    total = {k: res.total.get(k) for k in TOTAL_KEYS} if res.total else None
    out: dict[str, Any] = {
        "route": "agent",
        "status": res.status,
        "fallback_reason": res.fallback_reason,
        "infra_error": _infra_error(res),
        "tool_steps": res.tool_steps,
        "tool_errors": sum(
            s.kind == "tool" and s.status not in ("ok", "not_found") for s in res.steps
        ),
        "rejected": sum(s.status == "rejected" for s in res.steps),
        "forced": sum(s.kind == "llm" and s.forced for s in res.steps),
        "usage": res.usage,
        "stages": stage_times(res.steps),
        "usd": round(step_cost(res, roles), 6),
        "evidence_recall": evidence_recall(sample.gold_provision_ids, seen),
        "structured_total": total,
        "picked": [r["provision_id"] for r in res.rows],
        "period_gaps": period_gaps(res.rows, res.period),
    }
    if sample.category == "F" and sample.gold_total is not None:
        ok = total_correct(total, sample.gold_total) == 1.0
        out["structured_total_correct"] = ok
        out["failure_class"] = failure_class(
            status=res.status,
            fallback_reason=res.fallback_reason,
            gold_rows=sample.gold_rows or (),
            candidate_ids=seen,
            picked=res.rows,
            total_ok=ok,
        )
    return out


def _info(x: Any) -> dict[str, Any]:
    """A row's `info` with its value types (Result keeps them as object)."""
    return dict(x.info)


def run(
    samples: Sequence[Sample],
    system: AgentSystem,
    corpus: Mapping[str, Any],
    current: date,
    max_cost: float,
) -> list[Result]:
    out: list[Result] = []
    start_billed = system.billed_usd()
    for s in samples:
        spent = system.billed_usd() - start_billed  # cache hits cost nothing
        if spent > max_cost:
            raise SystemExit(f"--max-cost {max_cost}: billed {spent:.2f} USD; stopped")
        start = time.perf_counter()
        answer = system.answer(s, current)
        seconds = round(time.perf_counter() - start, 3)
        answer = replace(answer, info={**answer.info, "latency_s": seconds})
        # agent rows have no ranked list: retrieval metrics stay n/a, not 0
        out.append(score(s, answer, corpus, 5, _info(answer).get("route") == "fast"))
        print(s.id, _info(answer).get("route"), _info(answer).get("status"),
              out[-1].scores.get("total_fine_accuracy"), seconds, flush=True)  # fmt: skip
    return out


def system_summary(results: Sequence[Result]) -> dict[str, Any]:
    """§11.6 numbers beyond `summarize`: routes, fallbacks, steps, cost,
    latency per path and stage, failure classes."""
    import numpy as np

    def pct(xs: list[float]) -> dict[str, float] | None:
        if not xs:
            return None
        p50, p95 = np.percentile(xs, [50, 95])
        return {"p50": round(float(p50), 3), "p95": round(float(p95), 3), "n": len(xs)}

    agent = [r for r in results if _info(r).get("route") == "agent"]
    routed_ok = [
        (_info(r).get("route") == "agent") == (r.sample.category in "CF")
        for r in results
    ]
    classes: dict[str, int] = {}
    for r in agent:
        if c := _info(r).get("failure_class"):
            classes[c] = classes.get(c, 0) + 1
    reasons: dict[str, int] = {}
    for r in agent:
        if fr := _info(r).get("fallback_reason"):
            reasons[fr] = reasons.get(fr, 0) + 1
    n_agent = len(agent) or 1
    return {
        "router_accuracy": sum(routed_ok) / len(results) if results else None,
        "agent_questions": len(agent),
        "fallback_rate": sum(_info(r).get("status") == "fallback" for r in agent)
        / n_agent,
        "fallback_reasons": reasons,
        "infra_errors": sum(bool(_info(r).get("infra_error")) for r in agent),
        "forced_finish_share": sum(_info(r).get("forced", 0) > 0 for r in agent)
        / n_agent,
        "blocked_numbers": sum(_info(r).get("rejected", 0) for r in agent),
        "tool_steps_mean": sum(_info(r).get("tool_steps", 0) for r in agent) / n_agent,
        "tool_errors": sum(_info(r).get("tool_errors", 0) for r in agent),
        "failure_classes": classes,
        "usd_total": round(sum(float(_info(r).get("usd") or 0) for r in results), 4),
        "usd_per_agent_question": round(
            sum(float(_info(r).get("usd") or 0) for r in agent) / n_agent, 5
        ),
        "latency": {
            path: pct(
                [
                    float(_info(r)["latency_s"])
                    for r in results
                    if _info(r).get("route") == path
                ]
            )
            for path in ("fast", "agent")
        },
        "agent_stages_mean": {
            k: round(
                sum(_info(r).get("stages", {}).get(k, 0.0) for r in agent) / n_agent, 3
            )
            for k in ("llm", "tool", "check", "fallback")
        },
    }


def trials(repeats: Sequence[Sequence[Result]]) -> dict[str, list[bool | None]]:
    """Per question, one outcome per repeat: correct, wrong, or None (infra)."""
    out: dict[str, list[bool | None]] = {}
    for results in repeats:
        for r in results:
            metric = (
                "total_fine_accuracy" if r.sample.category == "F" else "fine_accuracy"
            )
            value = r.scores.get(metric)
            ok: bool | None = None if _info(r).get("infra_error") else value == 1.0
            out.setdefault(r.sample.id, []).append(ok)
    return out


# plan M10 step 5: a candidate's score scale is not bge's, so both thresholds
# (fast path refusal, agent's unlike rows) are set again. lupe on dev: every
# answerable question's top score is 0.99 or more, wrong comparison row 0.80
# (C028). distill-2: answerable 0.784 or more, the two lowest of group E 0.338 and
# 0.439; the wrong comparison row 0.513, the lowest right one counted 0.799
# `served` (decision 0007): lupe on the fast path, bge in the agent
SERVED = "served"
CANDIDATE_THRESHOLDS = {
    "lupe": (0.9, 0.9),
    "distill-2": (0.6, 0.6),
    SERVED: (0.9, 0.5),
}


def build_e12(
    chat: Any,
    corpus: Path,
    violations: Path,
    onnx: str | None,
    caches: Path = CACHES,
    candidate: str | None = None,
) -> Any:
    """The E12 answerer exactly as `run_eval --config E12` builds it, so the
    fast path inside the system is the baseline it is compared with.
    `candidate`: another reranker (plan M10), with its own refusal threshold."""
    from eval.baselines.b1 import BgeM3Embedder
    from eval.baselines.e import (
        E10_RERANK_WITH,
        E12_REFUSE_BELOW,
        MAX_SEQ_LENGTH,
        E,
    )
    from luatgt.ingest.extract import load_violations
    from luatgt.ingest.index import load_chunks
    from luatgt.ingest.subject import with_subjects
    from luatgt.retrieval.embed import OnnxEmbedder
    from luatgt.retrieval.expand import load_graph
    from luatgt.retrieval.rerank import BgeReranker, CachedReranker, OnnxReranker

    enc: Any = (
        OnnxEmbedder(Path("models/onnx/bge-m3") / onnx, MAX_SEQ_LENGTH)
        if onnx
        else BgeM3Embedder(MAX_SEQ_LENGTH)
    )
    inner: Any = (
        OnnxReranker(Path("models/onnx/bge-reranker-v2-m3") / onnx)
        if onnx
        else BgeReranker()
    )
    refuse_below = E12_REFUSE_BELOW
    if candidate is not None:
        from eval.rerank_bench import load_model

        bge = inner
        inner = load_model("lupe" if candidate == SERVED else candidate, None)
        refuse_below = CANDIDATE_THRESHOLDS[candidate][0]
    records = load_violations(violations)
    if not records:
        raise SystemExit(f"{violations}: no violation records")
    chunks = load_chunks(enc.count_tokens, corpus)
    records = with_subjects(records, chunks)  # as the API's pipeline
    e12 = E(
        "E12",
        chat,
        enc,
        chunks,
        graph=load_graph(corpus),
        reranker=CachedReranker(inner, caches / "e" / "rerank-cache.json"),
        cache_dir=Path("data/processed/e"),
        k_context=5,
        k_retrieve=K_RETRIEVE,
        records=records,
        lookup="context",
        corpus_ids=set(load_corpus(corpus)),
        refuse_below=refuse_below,
        retrieve_with="both",
        rerank_with=E10_RERANK_WITH,
        rerank_pool=None,
    )
    if candidate == SERVED:
        cache = caches / "e" / "rerank-cache-agent.json"
        e12.pipeline.agent_reranker = CachedReranker(bge, cache)
        e12.pipeline.agent_refuse_below = E12_REFUSE_BELOW
    return e12


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", choices=sorted(CONFIGS), required=True)
    p.add_argument("--split", choices=("dev", "test"), required=True)
    p.add_argument("--repeat", type=int, default=1)  # dev only: pass^k
    p.add_argument("--ids", nargs="+", default=None)  # dev only
    p.add_argument("--groups", nargs="+", default=None)  # dev only, e.g. C F
    p.add_argument("--max-cost", type=float, default=5.0)  # USD per run
    p.add_argument("--no-prefill-date", action="store_true")  # dev ablation
    p.add_argument("--no-force-finish", action="store_true")  # dev ablation
    p.add_argument("--steps", type=int, default=None)  # dev ablation: step budget
    p.add_argument("--allow-test-rerun", action="store_true")
    p.add_argument("--onnx", choices=("fp32", "int8"), default="int8")  # as E12
    # the finalists of plan M10 (one test run each); default: the served bge
    p.add_argument("--reranker", choices=sorted(CANDIDATE_THRESHOLDS), default=None)
    p.add_argument(
        "--dataset", type=Path, default=Path("eval/data/luatgt-temporalqa-v3.jsonl")
    )
    p.add_argument("--corpus", type=Path, default=Path("data/processed/consolidated"))
    p.add_argument(
        "--violations", type=Path, default=Path("data/processed/violations.jsonl")
    )
    p.add_argument("--caches", type=Path, default=CACHES)
    p.add_argument("--reports", type=Path, default=Path("eval/reports"))
    p.add_argument("--current", type=date.fromisoformat, default=None)
    args = p.parse_args(argv)
    test = args.split == "test"
    ablated = args.no_prefill_date or args.no_force_finish or args.steps is not None
    if args.steps is not None and args.steps < 1:
        print("--steps: at least 1", file=sys.stderr)
        return 1
    subset = args.ids is not None or args.groups is not None
    if test and (args.repeat != 1 or subset or ablated):
        print("--repeat, --ids, --groups, ablations: dev only (§11.4, Q6 A)",
              file=sys.stderr)  # fmt: skip
        return 1
    if test and args.reranker is not None and args.allow_test_rerun:
        print("--allow-test-rerun: a finalist runs on test once (plan M10 step 6)",
              file=sys.stderr)  # fmt: skip
        return 1
    if test and args.reranker == SERVED:
        print("--reranker served: chosen after the test run, dev only (decision 0007)",
              file=sys.stderr)  # fmt: skip
        return 1
    if args.reranker is not None and args.onnx != "int8":
        print("--reranker: int8 only, the other models would differ in precision",
              file=sys.stderr)  # fmt: skip
        return 1
    if args.repeat < 1:
        print("--repeat: at least 1", file=sys.stderr)
        return 1
    try:
        everything = load_samples(args.dataset)
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    samples = [s for s in everything if s.split == args.split]
    if args.ids is not None:
        samples = [s for s in samples if s.id in set(args.ids)]
    if args.groups is not None:
        samples = [s for s in samples if s.category in set(args.groups)]
    if not samples:
        print(f"{args.dataset}: no {args.split} samples selected", file=sys.stderr)
        return 1
    config = args.config + ("-ablate" if ablated else "")
    config += f"-{args.reranker}" if args.reranker else ""
    sha = hashlib.sha256(args.dataset.read_bytes()).hexdigest()
    prior = (
        None
        if args.allow_test_rerun or not test
        else _tested_before(args.reports, config, sha)
    )
    if prior is not None:
        print(
            f"{prior}: {config} already ran on this test split (§11.4)", file=sys.stderr
        )
        return 1
    commit, dirty = _git("rev-parse", "HEAD"), _dirty()
    if not commit or (test and dirty):
        print("commit required (and a clean tree for test)", file=sys.stderr)
        return 1
    estimate = EST_USD_PER_QUESTION[args.config] * len(samples) * args.repeat
    print(f"{len(samples)} questions x {args.repeat}: about {estimate:.2f} USD "
          f"(cap {args.max_cost:.2f} per repeat)", flush=True)  # fmt: skip

    os.environ.pop("DATABASE_URL", None)  # the local corpus, as run_eval
    from luatgt.agent import guard
    from luatgt.agent.backends import offline_history, pipeline_context
    from luatgt.agent.loop import Agent, Budget
    from luatgt.agent.prompts import PROMPT_VERSION
    from luatgt.llm import AzureChat, CachedChat, CachedToolChat
    from luatgt.retrieval.query_understanding import PROMPT_VERSION as QU_VERSION

    names = {role: os.environ.get(env, "") for role, env in DEPLOYMENT_ENV.items()}
    if not all(names.values()):
        print(f"missing environment variables: {sorted(DEPLOYMENT_ENV.values())}",
              file=sys.stderr)  # fmt: skip
        return 1
    chat: Any = AzureChat(names["answer"])
    if not test:  # a test run always calls the model (§11.4)
        chat = CachedChat(chat, args.caches / "chat-cache.json")
    e12 = build_e12(
        chat, args.corpus, args.violations, args.onnx, args.caches, args.reranker
    )
    if args.reranker:
        guard.UNLIKE_BELOW = CANDIDATE_THRESHOLDS[args.reranker][1]
    ctx = pipeline_context(e12.pipeline, offline_history(args.corpus))
    corpus = load_corpus(args.corpus)
    current = args.current or max(s.as_of for s in everything)
    driver_role, writer_role = CONFIGS[args.config]
    roles = {names[driver_role]: driver_role}
    if writer_role:
        roles[names[writer_role]] = writer_role
    now = datetime.now(UTC)
    run_id = f"{config}-{args.split}-{now:%Y%m%dT%H%M%SZ}"
    out_dir = args.reports / run_id
    repeats: list[list[Result]] = []
    for r in range(args.repeat):

        def model(role: str, r: int = r) -> Any:
            m: Any = AzureChat(names[role])
            return (
                m
                if test
                else CachedToolChat(m, args.caches / "agent-cache.json", repeat=r)
            )

        agent = Agent(
            ctx,
            model(driver_role),
            e12.pipeline.for_agent.answer,
            writer=model(writer_role) if writer_role else None,
            prefill_date=not args.no_prefill_date,
            force_finish=not args.no_force_finish,
            budget=Budget(steps=args.steps) if args.steps else Budget(),
        )
        system = AgentSystem(config, e12.pipeline, agent, roles)
        results = run(samples, system, corpus, current, args.max_cost)
        repeats.append(results)
        if r:
            write_report(out_dir / f"repeat-{r}", {"run_id": f"{run_id}/repeat-{r}"},
                         results, summarize(results, SEED))  # fmt: skip
    first = repeats[0]
    record: dict[str, Any] = {
        "run_id": run_id,
        "config": config,
        "split": args.split,
        "commit": commit,
        "dirty": dirty,
        "driver": names[driver_role],
        "writer": names[writer_role] if writer_role else None,
        "chat_model": names["answer"],
        "agent_prompt_version": PROMPT_VERSION,
        "qu_prompt_version": QU_VERSION,
        "prefill_date": not args.no_prefill_date,
        "force_finish": not args.no_force_finish,
        "reranker": e12.pipeline.reranker.name,
        "agent_reranker": (e12.pipeline.agent_reranker or e12.pipeline.reranker).name,
        "refuse_below": e12.pipeline.refuse_below,
        "unlike_below": guard.UNLIKE_BELOW,
        "rerank_pool": e12.pipeline.rerank_pool,
        "budget_steps": args.steps or Budget().steps,
        "repeat": args.repeat,
        "dataset": args.dataset.as_posix(),
        "dataset_sha256": sha,
        "corpus_sha256": _corpus_sha256(args.corpus),
        "violations_sha256": hashlib.sha256(args.violations.read_bytes()).hexdigest(),
        "onnx": args.onnx,
        "current": current.isoformat(),
        "resamples": RESAMPLES,
        "seed": SEED,
        "system": system_summary(first),
    }
    if args.repeat > 1:
        t = trials(repeats)
        agent_ids = {r.sample.id for r in first if _info(r).get("route") == "agent"}
        t_agent = {k: v for k, v in t.items() if k in agent_ids}
        record["consistency"] = {
            f"pass^{k}": round(consistency(t_agent, k), 4)
            for k in range(1, args.repeat + 1)
        } if t_agent else None  # fmt: skip
    write_report(out_dir, record, first, summarize(first, SEED))
    print("wrote", out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
