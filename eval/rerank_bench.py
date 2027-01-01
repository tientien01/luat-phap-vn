"""Offline reranker benchmark on dev, no LLM cost (plan M10 steps 1 and 2).

Usage, in this order:
  uv run python eval/rerank_bench.py build
  uv run python eval/rerank_bench.py score --model NAME [--threads N]
  uv run python eval/rerank_bench.py time            # run alone: CPU load skews it
  uv run python eval/rerank_bench.py report --out DIR --reference E12_DEV_RUN

`build` saves what the reranker is asked to score: per dev question the 30 fused
candidates of the served pipeline, and for the questions the router sends to the
agent each violation lookup (20 fused records) and provision search. Chat replies come from the caches of earlier dev
runs; an uncached prompt stops that question, it never calls the API.
"""

import argparse
import hashlib
import importlib
import json
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, replace
from datetime import date
from pathlib import Path
from statistics import mean
from types import SimpleNamespace
from typing import Any

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.metrics.ci import (
    bootstrap_ci,
    cluster_paired_bootstrap_diff,
    paired_bootstrap_diff,
    provision_clusters,
)
from eval.metrics.retrieval import mrr, recall_at_k
from luatgt.ingest.fetch import utf8_stdio
from luatgt.retrieval.rerank import CachedReranker, OnnxReranker, Reranker

DATASET = Path("eval/data/luatgt-temporalqa-v3.jsonl")
WORK = Path("data/processed/rerank")
CHAT = "answer-main"  # the deployment name in the chat caches' keys
CURRENT = date(2026, 12, 23)  # as the reference E12 and A41 dev runs
POOLS = (10, 20, 30)
SERVED_POOL = 10
FAST_K, AGENT_K = 30, 20
METRICS = ("recall@5", "mrr", "hit@1")
REFERENCE = "bge"
STUDENT = "lupe"  # what the distilled models started from
# name -> (export folder, max tokens per query + passage; mminilm and phoranker
# have no positions beyond theirs)
MODELS = {
    REFERENCE: ("bge-reranker-v2-m3", 1024),
    "mminilm": ("mminilm", 512),
    # 512 tokens cut long clauses and cost both 0.02 to 0.03 of Recall@5 on dev
    "horizon": ("horizon", 1024),
    "lupe": ("lupe", 1024),
    "phoranker": ("phoranker", 256),
}
# one per training seed, exported once the Kaggle run is back
MODELS |= {f"distill-{seed}": (f"distill-{seed}", 1024) for seed in range(3)}


@dataclass(frozen=True)
class Case:
    """One rerank call; candidates in fused order."""

    id: str
    group: str
    style: str
    # "fast"; for a question routed to the agent: "agent" (violation lookup),
    # "search" (provision search), "fallback" (the fast path when the agent fails)
    path: str
    query: str
    texts: tuple[str, ...]
    provision_ids: tuple[tuple[str, ...], ...]
    gold: tuple[str, ...]


def write_cases(path: Path, cases: Sequence[Case]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(asdict(c), ensure_ascii=False) + "\n" for c in cases]
    path.write_text("".join(lines), encoding="utf-8", newline="\n")


def load_cases(path: Path) -> list[Case]:
    out = []
    # split("\n"), not splitlines(): a text may hold a raw U+2028
    for line in path.read_text(encoding="utf-8").split("\n"):
        if line:
            d = json.loads(line)
            d["texts"], d["gold"] = tuple(d["texts"]), tuple(d["gold"])
            d["provision_ids"] = tuple(tuple(ids) for ids in d["provision_ids"])
            out.append(Case(**d))
    return out


def rerank_order(n: int, scores: Sequence[float] | None, pool: int) -> list[int]:
    """The served order: the first `pool` by score, ties and tail as fused."""
    if scores is None:
        return list(range(n))
    if len(scores) != n:
        raise ValueError(f"{len(scores)} scores for {n} candidates")
    head = sorted(range(min(pool, n)), key=lambda i: -scores[i])
    return head + list(range(len(head), n))


def question_metrics(
    cases: Sequence[Case], scores: Sequence[Sequence[float]] | None, pool: int
) -> dict[str, dict[str, float]]:
    """Per question with gold. Several cases of one question (the agent looks up
    each behavior): Recall@5 over the union of their top 5, the rest averaged."""
    if scores is not None and len(scores) != len(cases):
        raise ValueError(f"{len(scores)} score lists for {len(cases)} cases")
    ranked: dict[str, list[list[tuple[str, ...]]]] = {}
    gold: dict[str, tuple[str, ...]] = {}
    for i, c in enumerate(cases):
        if c.gold:
            order = rerank_order(len(c.texts), scores[i] if scores else None, pool)
            ranked.setdefault(c.id, []).append([c.provision_ids[j] for j in order])
            gold[c.id] = c.gold
    out = {}
    for qid, lists in ranked.items():
        want = gold[qid]
        top = [ids for items in lists for ids in items[:5]]
        out[qid] = {
            "recall@5": recall_at_k(top, want, len(top)),
            "mrr": mean(mrr(items, want) for items in lists),
            "hit@1": mean(recall_at_k(items, want, 1) > 0 for items in lists),
        }
    return out


def auc(answerable: Sequence[float], refused: Sequence[float]) -> float | None:
    """P(an answerable question's top score > a refused one's), ties 0.5."""
    if not answerable or not refused:
        return None
    wins = [(a > r) + 0.5 * (a == r) for a in answerable for r in refused]
    return sum(wins) / len(wins)


def compare(
    run: Mapping[str, float],
    ref: Mapping[str, float],
    gold: Mapping[str, Sequence[str]],
) -> tuple[float, float, float]:
    """run minus ref with the 95% CI over clusters of shared gold (§11.4)."""
    if set(run) != set(ref):
        raise ValueError("compare needs the same question ids on both sides")
    ids = sorted(run)
    clusters = provision_clusters((q, gold[q]) for q in ids)
    return cluster_paired_bootstrap_diff(
        [run[q] for q in ids], [ref[q] for q in ids], [clusters[q] for q in ids]
    )


# --- build -----------------------------------------------------------------


class _Uncached(RuntimeError):
    pass


class _NoModel:
    """Stands in for the chat model behind the caches: a miss costs nothing."""

    name = CHAT

    def chat(self, messages: list[dict[str, str]]) -> str:
        raise _Uncached("prompt not in the chat cache")

    def chat_tools(self, messages: Any, tools: Any, **kwargs: Any) -> Any:
        raise _Uncached("prompt not in the agent cache")


class _KeepOrder:
    """Records the query and keeps the fused order."""

    name = "keep-order"

    def __init__(self) -> None:
        self.query = ""

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        self.query = query
        return [-float(i) for i in range(len(texts))]


def _merged(name: str) -> Path:
    """The dev runs' chat caches in one file, so none of them is written to."""
    data: dict[str, Any] = {}
    for folder in (".", "part-f", "part-fast"):
        path = Path("data/processed") / folder / name
        if path.exists():
            data |= json.loads(path.read_text(encoding="utf-8"))
    out = WORK / name
    out.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return out


def build(path: Path) -> None:
    from eval.run_agent_eval import build_e12
    from eval.schema import load_samples
    from luatgt.agent.backends import (
        behavior_matcher,
        offline_history,
        pipeline_context,
    )
    from luatgt.agent.loop import Agent
    from luatgt.llm import CachedChat, CachedToolChat
    from luatgt.retrieval import query_understanding as qu

    WORK.mkdir(parents=True, exist_ok=True)
    chat = CachedChat(_NoModel(), _merged("chat-cache.json"))
    e12 = build_e12(
        chat,
        Path("data/processed/consolidated"),
        Path("data/processed/violations.jsonl"),
        "int8",
    )
    served = e12.pipeline
    served.reranker = CachedReranker(served.reranker.inner, _bge_cache())
    # the served code up to the reranker: every question then ends as "low
    # score", so no answer is written and `ranked` is the fused pool
    recorder = _KeepOrder()
    fused = replace(
        served, reranker=recorder, rerank_pool=FAST_K, refuse_below=float("inf")
    )
    ctx = pipeline_context(served, offline_history())
    by_fusion = behavior_matcher(ctx.records, served.dense.embedder, None)
    lookups: list[tuple[str, list[Any]]] = []

    def match(text: str, pool: Any, limit: int) -> Any:
        lookups.append((text, [r for r, _ in by_fusion(text, pool, AGENT_K)]))
        return ctx.match(text, pool, limit)

    unranked = replace(served, reranker=None)
    searches: list[tuple[str, list[Any]]] = []

    def search(query: str, period: Any, vehicle: str | None, limit: int) -> Any:
        found = unranked.rank(query, period, vehicle, max(SERVED_POOL, limit))
        searches.append((query, [c for c, _ in found]))
        return ctx.search(query, period, vehicle, limit)

    agent = Agent(
        replace(ctx, match=match, search=search),
        CachedToolChat(_NoModel(), _merged("agent-cache.json")),
        served.answer,
        clock=lambda: 0.0,  # a slow laptop must not cut a replay short
    )
    cases: list[Case] = []
    cut = []
    for s in load_samples(DATASET):
        if s.split != "dev":
            continue
        query = qu.understand(chat, s.question)
        gen = fused.answer(s.question, CURRENT, query=query)
        routed = query.intent in qu.ROUTED
        # larger pools are an option for the fast path only
        path_name, size = ("fallback", SERVED_POOL) if routed else ("fast", FAST_K)
        gold = s.gold_provision_ids
        base = Case(s.id, s.category, s.style, path_name, "", (), (), gold)
        cases.append(
            replace(
                base,
                query=recorder.query if gen.ranked else "",
                texts=tuple(c.text for c in gen.ranked[:size]),
                provision_ids=tuple(c.provision_ids for c in gen.ranked[:size]),
            )
        )
        if not routed:
            continue
        lookups.clear()
        searches.clear()
        try:
            result = agent.run(
                [{"role": "user", "content": s.question}], CURRENT, None,
                fallback=lambda *_, g=gen: g, comparison=query.intent == qu.COMPARE,
            )  # fmt: skip
            if result.fallback_reason:
                cut.append(f"{s.id} {result.fallback_reason}")
        except _Uncached:
            cut.append(f"{s.id} uncached")
        calls = [
            replace(
                base,
                path="agent",
                query=text,
                texts=tuple(r.behavior_text for r in records),
                provision_ids=tuple((r.provision_id,) for r in records),
            )
            for text, records in lookups
        ] + [
            replace(
                base,
                path="search",
                query=text,
                texts=tuple(c.text for c in chunks),
                provision_ids=tuple(c.provision_ids for c in chunks),
            )
            for text, chunks in searches
        ]
        cases += dict.fromkeys(calls)  # a repeated call is one ranking task
    write_cases(path, cases)
    for name in ("fast", "fallback", "agent", "search"):
        part = [c for c in cases if c.path == name]
        print(f"{name}: {len(part)} cases of {len({c.id for c in part})} questions, "
              f"{sum(not c.texts for c in part)} with no candidates")  # fmt: skip
    print(f"agent replays that ended in a fallback: {cut}")


# --- score and time --------------------------------------------------------


def _bge_cache() -> Path:
    """bge scores of earlier runs, copied so this benchmark never edits them."""
    path = WORK / "bge-cache.json"
    if not path.exists():
        source = Path("data/processed/e/rerank-cache.json")
        path.write_bytes(source.read_bytes() if source.exists() else b"{}")
    return path


class PhoTokens:
    """PhoRanker's published tokenizer.json holds 66,119 tokens, its model 64,001:
    the rest are unknown words, as in the original Python tokenizer."""

    SIZE, UNK = 64001, 3

    def __init__(self, inner: Any) -> None:
        self.inner = inner

    def encode_batch(self, pairs: Any) -> list[Any]:
        return [
            SimpleNamespace(
                ids=[i if i < self.SIZE else self.UNK for i in e.ids],
                attention_mask=e.attention_mask,
            )
            for e in self.inner.encode_batch(pairs)
        ]


class Segmented:
    """PhoRanker was trained on word-segmented text; pyvi joins the words."""

    def __init__(self, inner: Reranker) -> None:
        vi: Any = importlib.import_module("pyvi.ViTokenizer")  # as `hybrid`
        self._segment = vi.tokenize
        self.inner, self.name = inner, inner.name + "#pyvi"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        words = [self._segment(t) for t in texts]
        return self.inner.score(self._segment(query), words)


def load_model(name: str, threads: int | None, precision: str = "int8") -> Reranker:
    folder, max_length = MODELS[name]
    path = Path("models/onnx") / folder / precision
    model = OnnxReranker(path, max_length, threads)
    if name != "phoranker":
        return model
    model._tok = PhoTokens(model._tok)
    return Segmented(model)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score_model(path: Path, name: str, precision: str, threads: int | None) -> None:
    model = load_model(name, threads, precision)
    label = name if precision == "int8" else f"{name}-{precision}"
    cache = _bge_cache() if label == REFERENCE else WORK / f"cache-{label}.json"
    model = CachedReranker(model, cache)
    start = time.perf_counter()
    scores = [model.score(c.query, c.texts) for c in load_cases(path)]
    out = {"cases_sha256": _sha(path), "model": model.name, "scores": scores}
    (WORK / f"scores-{label}.json").write_text(json.dumps(out), encoding="utf-8")
    print(f"{label}: {sum(map(len, scores))} pairs, {time.perf_counter() - start:.0f}s")


def to_time() -> list[str]:
    """Every model but the distilled ones not exported yet."""
    root = Path("models/onnx")
    return [
        name
        for name, (folder, _) in MODELS.items()
        if not name.startswith("distill-") or (root / folder).exists()
    ]


def time_models(path: Path, n: int, threads: int) -> None:
    """Seconds to rerank the served pool, models taking turns on each question."""
    import numpy as np

    cases = [c for c in load_cases(path) if c.path == "fast" and len(c.texts) >= 10]
    picks = np.random.default_rng(0).choice(len(cases), n, replace=False)
    models = {name: load_model(name, threads) for name in to_time()}
    for m in models.values():  # the first call allocates buffers
        m.score(cases[0].query, cases[0].texts[:2])
    seconds: dict[str, list[float]] = {name: [] for name in models}
    names = list(models)
    for turn, i in enumerate(picks):
        shift = turn % len(names)
        for name in names[shift:] + names[:shift]:
            start = time.perf_counter()
            models[name].score(cases[i].query, cases[i].texts[:SERVED_POOL])
            seconds[name].append(time.perf_counter() - start)
    ref = seconds[REFERENCE]
    out = {
        name: {
            "mean_s": round(mean(s), 3),
            "ratio": round(sum(s) / sum(ref), 3),
            "ratio_min": round(min(a / b for a, b in zip(s, ref, strict=True)), 3),
            "ratio_max": round(max(a / b for a, b in zip(s, ref, strict=True)), 3),
        }
        for name, s in seconds.items()
    }
    record = {
        "cases_sha256": _sha(path),
        "questions": n,
        "threads": threads,
        "pool": SERVED_POOL,
        "names": {name: m.name for name, m in models.items()},
        "models": out,
    }
    (WORK / "time.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    print(json.dumps(record, indent=1))


# --- report ----------------------------------------------------------------


def reference_gap(cases: Sequence[Case], scores: Any, run: Path) -> dict[str, Any]:
    """The bge ranking here against the top 10 stored by an E12 dev run. With
    the same pool the order must be the same; a changed pool means the corpus or
    the query understanding changed since."""
    rows = (run / "results.jsonl").read_text(encoding="utf-8").split("\n")
    stored = {r["id"]: r for r in map(json.loads, filter(None, rows))}
    same: list[str] = []
    reordered: list[str] = []
    other: list[str] = []
    for c, s in zip(cases, scores, strict=True):
        if c.path not in ("fast", "fallback") or c.id not in stored:
            continue
        old = [tuple(ids) for ids in stored[c.id]["retrieved"]]
        order = rerank_order(len(c.texts), s, SERVED_POOL)[:SERVED_POOL]
        new = [c.provision_ids[i] for i in order]
        bucket = same if old == new else reordered if set(old) == set(new) else other
        bucket.append(c.id)
    means = {
        m: mean(r["scores"][m] for r in stored.values() if r["scores"][m] is not None)
        for m in ("recall@5", "mrr")
    }
    return {
        "run": run.name,
        "stored": means,
        "identical": len(same),
        "same_pool_other_order": reordered,
        "other_pool": other,
    }


def slices(cases: Sequence[Case]) -> dict[str, list[Case]]:
    fast = [c for c in cases if c.path == "fast" and c.gold]
    lookups = [c for c in cases if c.path == "agent"]
    out = {
        "fast": fast,
        "fast colloquial": [c for c in fast if c.style == "colloquial"],
    }
    out |= {f"fast {g}": [c for c in fast if c.group == g] for g in "ABD"}
    out["agent lookup"] = lookups
    out |= {f"agent lookup {g}": [c for c in lookups if c.group == g] for g in "CF"}
    out["agent search"] = [c for c in cases if c.path == "search"]
    # every question on the fast path, as an E12 run counts them
    out["E12 view"] = [c for c in cases if c.path in ("fast", "fallback")]
    return {k: v for k, v in out.items() if v}


def refusal(cases: Sequence[Case], scores: Any, pool: int) -> dict[str, Any]:
    """Top score of group E against answerable fast-path questions, among those
    that reach the reranker."""
    top: dict[bool, list[float]] = {True: [], False: []}
    for c, s in zip(cases, scores, strict=True):
        if c.path == "fast" and c.texts and c.group in "ABDE":
            top[c.group == "E"].append(max(s[:pool]))
    kept = sorted(top[False])
    cut = kept[len(kept) // 50]  # refusing below it loses 2% of the answerable
    return {
        "auc": auc(top[False], top[True]),
        "answerable": len(kept),
        "refused": len(top[True]),
        "threshold_2pct": cut,
        "refused_below": sum(x < cut for x in top[True]),
    }


def report(path: Path, out: Path, reference: Path) -> None:
    cases = load_cases(path)
    sha = _sha(path)
    scores: dict[str, Any] = {}
    names: dict[str, str | None] = {}
    for f in sorted(WORK.glob("scores-*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["cases_sha256"] != sha:
            raise SystemExit(f"{f}: scored another build of {path}; score it again")
        label = f.stem.removeprefix("scores-")
        scores[label], names[label] = d["scores"], d["model"]
    scores["none"], names["none"] = None, None
    gold = {c.id: c.gold for c in cases}
    result: dict[str, Any] = {}
    for part, chosen in slices(cases).items():
        index = [i for i, c in enumerate(cases) if c in chosen]
        pools: tuple[int, ...] = POOLS if part.startswith("fast") else (SERVED_POOL,)
        if part.startswith("agent"):
            pools = (AGENT_K,)
        for pool in pools:
            table = {
                label: question_metrics(
                    chosen, None if s is None else [s[i] for i in index], pool
                )
                for label, s in scores.items()
            }
            # always against what is served: bge on 10 candidates (agent: 20)
            base = question_metrics(
                chosen,
                [scores[REFERENCE][i] for i in index],
                pools[0],
            )
            start = table.get(STUDENT)  # same pool: only the training differs
            for label, per in table.items():
                cell = result.setdefault(part, {}).setdefault(f"pool {pool}", {})
                cell[label] = {"n": len(per)} | {
                    m: {
                        "value": bootstrap_ci([v[m] for v in per.values()]),
                        "minus_served": compare(
                            {q: v[m] for q, v in per.items()},
                            {q: v[m] for q, v in base.items()},
                            gold,
                        ),
                        "minus_served_per_question": paired_bootstrap_diff(
                            [per[q][m] for q in sorted(per)],
                            [base[q][m] for q in sorted(per)],
                        ),
                    }
                    for m in METRICS
                }
                if start is not None and label.startswith("distill-"):
                    for m in METRICS:
                        cell[label][m]["minus_student"] = compare(
                            {q: v[m] for q, v in per.items()},
                            {q: v[m] for q, v in start.items()},
                            gold,
                        )
    summary = {
        "cases_sha256": sha,
        "dataset_sha256": _sha(DATASET),
        "models": names,
        "reference": reference_gap(cases, scores[REFERENCE], reference),
        "slices": result,
        "refusal": {
            label: refusal(cases, s, SERVED_POOL)
            for label, s in scores.items()
            if s is not None
        },
    }
    if (WORK / "time.json").exists():
        timing = json.loads((WORK / "time.json").read_text(encoding="utf-8"))
        if timing["cases_sha256"] != sha:
            raise SystemExit("time.json timed another build of the cases")
        for label, name in timing["names"].items():
            if label in names and names[label] != name:
                raise SystemExit(f"time.json timed other weights of {label}; run time")
        summary["time"] = timing
    out.mkdir(parents=True, exist_ok=True)
    text = json.dumps(summary, ensure_ascii=False, indent=1) + "\n"
    (out / "summary.json").write_text(text, encoding="utf-8", newline="\n")
    lines = ["# Reranker benchmark, dev", ""]
    for part, by_pool in result.items():
        for pool_name, cell in by_pool.items():
            n = next(iter(cell.values()))["n"]
            lines += [
                f"## {part}, {pool_name}, n = {n}",
                "",
                "| model | "
                + " | ".join(METRICS)
                + " | Recall@5 minus served | Hit@1 minus served"
                + f" | Hit@1 minus {STUDENT} |",
                "|---" * (len(METRICS) + 4) + "|",
            ]
            for label, v in cell.items():
                values = [f"{v[m]['value'][0]:.3f}" for m in METRICS]
                for m in ("recall@5", "hit@1"):
                    d = v[m]["minus_served"]
                    values.append(f"{d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}]")
                d = v["hit@1"].get("minus_student")
                values.append(f"{d[0]:+.3f} [{d[1]:+.3f}, {d[2]:+.3f}]" if d else "")
                lines.append(f"| {label} | " + " | ".join(values) + " |")
            lines.append("")
    (out / "report.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print("\n".join(lines))
    print(json.dumps({k: summary[k] for k in ("reference", "refusal")}, indent=1))


def main(argv: Sequence[str] | None = None) -> int:
    utf8_stdio()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("command", choices=("build", "score", "time", "report"))
    p.add_argument("--cases", type=Path, default=WORK / "cases-dev.jsonl")
    p.add_argument("--model", choices=sorted(MODELS))
    p.add_argument("--precision", choices=("int8", "fp32"), default="int8")
    p.add_argument("--threads", type=int, default=2)
    p.add_argument("--n", type=int, default=8)
    p.add_argument("--out", type=Path)
    p.add_argument("--reference", type=Path)
    args = p.parse_args(argv)
    if args.command == "build":
        build(args.cases)
    elif args.command == "score":
        if args.model is None:
            p.error("score needs --model")
        score_model(args.cases, args.model, args.precision, args.threads)
    elif args.command == "time":
        time_models(args.cases, args.n, args.threads)
    else:
        if args.out is None or args.reference is None:
            p.error("report needs --out and --reference")
        report(args.cases, args.out, args.reference)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
