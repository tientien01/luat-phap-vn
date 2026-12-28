"""Run a baseline over one split and write its report (plan M3, step 8).

Usage: uv run python eval/run_eval.py --config B0|B1|E1..E12 --split dev|test
[--dataset PATH] [--corpus DIR] [--reports DIR] [--current YYYY-MM-DD]
[--allow-test-rerun] [--lookup context|query] [--refuse-below SCORE]
[--violations PATH]
Environment: AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY,
AZURE_OPENAI_API_VERSION and AZURE_OPENAI_ANSWER_DEPLOYMENT (one model for B0
and B1). B1 and E1–E5 need `uv sync --group embed`.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING

if not __package__:  # run as a script: make the repo root importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")  # before deepeval loads

from deepeval.metrics import BaseMetric
from deepeval.test_case import LLMTestCase

from eval.baselines import Answer, Answerer, Passage
from eval.metrics.agent import score_total
from eval.metrics.answer import (
    CitationPrecisionMetric,
    CitationRecallMetric,
    FineAccuracyMetric,
    PeriodFineAccuracyMetric,
    is_refusal,
    parse_citations,
)
from eval.metrics.retrieval import mrr, recall_at_k, temporal_precision
from eval.report import summarize, write_report
from eval.schema import DatasetError, Sample, load_samples
from eval.validate_dataset import load_corpus, version_at
from luatgt.ingest.consolidate import Version
from luatgt.ingest.fetch import utf8_stdio
from luatgt.llm import AzureChat, CachedChat, ChatModel, LLMConfigError

if TYPE_CHECKING:
    from eval.baselines.b1 import Embedder
    from luatgt.ingest.index import Chunk
    from luatgt.retrieval.rerank import Reranker

K_RETRIEVE = 10
RESAMPLES, SEED = 1000, 0


@dataclass(frozen=True)
class Result:
    sample: Sample
    answer: str
    citations: tuple[str, ...]
    retrieved: tuple[tuple[str, ...], ...]  # provision ids per ranked passage
    scores: dict[str, float | None]
    empty: bool  # blank answer, e.g. a content-filter block
    info: Mapping[str, object] = field(default_factory=dict)


def _valid(p: Passage, corpus: Mapping[str, Sequence[Version]], day: date) -> bool:
    """B1 holds enacted text: valid only while that text is the version in force
    (an amended version means the chunk's wording is stale). An E chunk is one
    version: valid when its interval holds the day."""
    if p.valid_from is not None:
        return p.valid_from <= day and (p.valid_to is None or day < p.valid_to)

    def enacted_in_force(pid: str) -> bool:
        v = version_at(corpus.get(pid, ()), day)
        return v is not None and v.amended_by is None

    return all(enacted_in_force(pid) for pid in p.provision_ids)


def score(
    sample: Sample,
    answer: Answer,
    corpus: Mapping[str, Sequence[Version]],
    k_context: int = 5,
    retrieval: bool = False,
) -> Result:
    text = answer.text
    gold = sample.gold_provision_ids
    tc = LLMTestCase(
        input=sample.question,
        actual_output=text,
        expected_output=sample.gold_answer,
        metadata={"gold_provision_ids": list(gold)},
    )

    def measured(metric: BaseMetric) -> float | None:
        metric.measure(tc)
        return None if metric.skipped else metric.score

    group = sample.category
    items = [set(p.provision_ids) for p in answer.retrieved]
    ranked = bool(items) or retrieval
    fine = PeriodFineAccuracyMetric() if group == "C" else FineAccuracyMetric()
    scores: dict[str, float | None] = {
        "fine_accuracy": measured(fine) if group in "ABC" else None,
        "total_fine_accuracy": score_total(sample, text),  # group F (Q7 A)
        "citation_precision": (
            measured(CitationPrecisionMetric()) if group in "ABCD" else None
        ),
        "citation_recall": (
            measured(CitationRecallMetric()) if group in "ABCD" else None
        ),
        "refusal_correct": float(is_refusal(text) == (group == "E")),
        # a retrieving config that finds nothing scores 0, not "skipped"
        "recall@5": recall_at_k(items, gold, 5) if ranked and gold else None,
        "recall@10": recall_at_k(items, gold, 10) if ranked and gold else None,
        "mrr": mrr(items, gold) if ranked and gold else None,
        "temporal_precision": temporal_precision(
            [_valid(p, corpus, sample.as_of) for p in answer.retrieved]  # §11.2
        ),
    }
    return Result(
        sample=sample,
        answer=text,
        citations=tuple(parse_citations(text)),
        retrieved=tuple(p.provision_ids for p in answer.retrieved),
        scores=scores,
        empty=not text.strip(),
        info=answer.info,
    )


def run(
    samples: Sequence[Sample],
    answerer: Answerer,
    corpus: Mapping[str, Sequence[Version]],
    current: date,
    k_context: int = 5,
) -> list[Result]:
    retrieval = answerer.name != "B0"  # closed-book has no retrieval metrics
    out = []
    for s in samples:
        start = time.perf_counter()
        answer = answerer.answer(s, current)
        seconds = round(time.perf_counter() - start, 3)  # §11.2 latency
        answer = replace(answer, info={**answer.info, "latency_s": seconds})
        out.append(score(s, answer, corpus, k_context, retrieval))
    return out


ROOT = Path(__file__).resolve().parents[1]  # the code's repo, whatever the cwd


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False
    ).stdout.strip()


def _dirty() -> bool:
    # run folders under eval/reports/ are outputs, not code (M7 `dirty` records)
    return bool(_git("status", "--porcelain", "--", ".", ":(exclude)eval/reports"))


def _corpus_sha256(folder: Path) -> str:
    h = hashlib.sha256()
    for path in sorted(folder.glob("*.json")):
        h.update(path.name.encode("utf-8") + b"\0" + path.read_bytes())
    return h.hexdigest()


def _tested_before(reports: Path, config: str, sha: str) -> Path | None:
    for path in sorted(reports.glob("*/run.json")):
        r = json.loads(path.read_text(encoding="utf-8"))
        if (r.get("config"), r.get("split"), r.get("dataset_sha256")) == (
            config,
            "test",
            sha,
        ):
            return path.parent
    return None


E8_RETRIEVE_WITH = "both"  # the E8 variant dev picked (plan M6a step 1)


def main(
    argv: Sequence[str] | None = None,
    chat: ChatModel | None = None,
    embedder: "Embedder | None" = None,
    passages: Sequence[Passage] | None = None,
    chunks: "Sequence[Chunk] | None" = None,
    graph: Mapping[str, Sequence[tuple[str, date, date | None]]] | None = None,
    reranker: "Reranker | None" = None,
) -> int:
    utf8_stdio()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        choices=(
            "B0",
            "B1",
            "E1",
            "E2",
            "E3",
            "E4",
            "E5",
            "E6",
            "E7",
            "E8",
            "E9",
            "E10",
            "E11",
            "E12",
        ),
        required=True,
    )
    parser.add_argument("--lookup", choices=("context", "query"), default="context")
    parser.add_argument("--refuse-below", type=float, default=None)
    # E configs only: models/export_onnx.py exports instead of torch (M6a step 2)
    parser.add_argument("--onnx", choices=("fp32", "int8"), default=None)
    parser.add_argument(
        "--retrieve-with", choices=("rewritten", "both"), default=E8_RETRIEVE_WITH
    )
    # E10+ only; default: the variant dev picked (plan M7 step 1)
    parser.add_argument(
        "--rerank-with", choices=("question", "rewritten", "max"), default=None
    )
    parser.add_argument(
        "--violations", type=Path, default=Path("data/processed/violations.jsonl")
    )
    parser.add_argument("--split", choices=("dev", "test"), required=True)
    parser.add_argument(
        "--dataset", type=Path, default=Path("eval/data/luatgt-temporalqa-v1.jsonl")
    )
    parser.add_argument(
        "--corpus", type=Path, default=Path("data/processed/consolidated")
    )
    parser.add_argument("--reports", type=Path, default=Path("eval/reports"))
    parser.add_argument("--current", type=date.fromisoformat, default=None)
    parser.add_argument("--allow-test-rerun", action="store_true")
    parser.add_argument("--rerank-pool", type=int, default=None)  # A1, dev only
    parser.add_argument("--ids", nargs="+", default=None)  # dev-only probe subset
    args = parser.parse_args(argv)
    if args.onnx and args.config in ("B0", "B1"):
        print(f"--onnx is for E configs, not {args.config}", file=sys.stderr)
        return 1
    if args.split == "test" and args.retrieve_with != E8_RETRIEVE_WITH:
        # §11.4: test runs once, for the variant dev picked (plan M6a step 1)
        print(f"--retrieve-with {args.retrieve_with}: dev only", file=sys.stderr)
        return 1
    if args.rerank_pool is not None and args.config in (
        "B0",
        "B1",
        "E1",
        "E2",
        "E3",
        "E4",
    ):
        print(f"--rerank-pool: no reranker in {args.config}", file=sys.stderr)
        return 1
    if args.rerank_pool is not None and args.split == "test":
        print("--rerank-pool: dev only until a config fixes it", file=sys.stderr)
        return 1
    if args.ids is not None and args.split == "test":
        print("--ids: dev only; test runs the whole split (§11.4)", file=sys.stderr)
        return 1
    if args.rerank_with is not None and args.config not in ("E10", "E11", "E12"):
        print(f"--rerank-with: E10 only, not {args.config}", file=sys.stderr)
        return 1
    if args.config in ("E10", "E11", "E12"):
        from eval.baselines.e import E10_RERANK_WITH

        args.rerank_with = args.rerank_with or E10_RERANK_WITH
        if args.split == "test" and args.rerank_with != E10_RERANK_WITH:
            print(f"--rerank-with {args.rerank_with}: dev only", file=sys.stderr)
            return 1

    try:
        everything = load_samples(args.dataset)
    except (DatasetError, OSError) as e:
        print(e, file=sys.stderr)
        return 1
    samples = [s for s in everything if s.split == args.split]
    if args.ids is not None:
        unknown = sorted(set(args.ids) - {s.id for s in samples})
        if unknown:
            print(f"--ids: not in {args.split}: {' '.join(unknown)}", file=sys.stderr)
            return 1
        samples = [s for s in samples if s.id in args.ids]
    if not samples:
        print(f"{args.dataset}: no {args.split} samples", file=sys.stderr)
        return 1
    sha = hashlib.sha256(args.dataset.read_bytes()).hexdigest()
    prior = (
        None
        if args.allow_test_rerun or args.split != "test"
        else (_tested_before(args.reports, args.config, sha))
    )
    if prior is not None:
        print(
            f"{prior}: {args.config} already ran on this test split "
            "(SPEC §11.4: once per milestone); pass --allow-test-rerun",
            file=sys.stderr,
        )
        return 1
    corpus = load_corpus(args.corpus)
    if not any(args.corpus.glob("*.json")):
        print(f"{args.corpus}: no consolidated corpus (*.json)", file=sys.stderr)
        return 1
    commit = _git("rev-parse", "HEAD")
    if not commit:  # §11.4: a run record without its commit is not reproducible
        print(f"{ROOT}: git rev-parse HEAD failed", file=sys.stderr)
        return 1
    dirty = _dirty()  # the tree the run starts from, recorded next to `commit`
    if args.split == "test" and dirty:  # §11.4: a test run must be reproducible
        print(f"{ROOT}: uncommitted changes; commit before a test run", file=sys.stderr)
        return 1
    if chat is None:
        deployment = os.environ.get("AZURE_OPENAI_ANSWER_DEPLOYMENT", "")
        try:
            if not deployment:
                raise LLMConfigError(
                    "missing environment variables: AZURE_OPENAI_ANSWER_DEPLOYMENT"
                )
            chat = AzureChat(deployment)
        except LLMConfigError as e:
            print(e, file=sys.stderr)
            return 1
        if args.split == "dev":  # a test run always calls the model (§11.4)
            chat = CachedChat(chat, Path("data/processed/chat-cache.json"))

    # imported here so score/run/report work without the baselines' deps
    from eval.baselines.b0 import B0
    from eval.baselines.prompt import PROMPT_VERSION

    k_context = 5
    k_candidates: int | None = None
    extra: dict[str, object] = {}
    answerer: Answerer
    if args.config == "B0":
        answerer = B0(chat)
    elif args.config == "B1":
        from eval.baselines.b1 import B1, BgeM3Embedder, load_passages

        if embedder is None or passages is None:
            bge = BgeM3Embedder()
            if embedder is None:
                embedder = bge
            if passages is None:
                passages = load_passages(bge.count_tokens)  # chunks sized by bge-m3
        answerer = B1(
            chat,
            embedder,
            passages,
            k_context=k_context,
            k_retrieve=K_RETRIEVE,
            cache_dir=Path("data/processed/b1"),
        )
    else:
        from eval.baselines.b1 import BgeM3Embedder
        from eval.baselines.e import K_CANDIDATES, MAX_SEQ_LENGTH, E

        k_candidates = K_CANDIDATES
        from luatgt.ingest.index import load_chunks
        from luatgt.retrieval.expand import load_graph

        if embedder is None or chunks is None:
            from luatgt.retrieval.embed import OnnxEmbedder

            enc: BgeM3Embedder | OnnxEmbedder
            if args.onnx:
                enc = OnnxEmbedder(
                    Path("models/onnx/bge-m3") / args.onnx, MAX_SEQ_LENGTH
                )
            else:
                enc = BgeM3Embedder(MAX_SEQ_LENGTH)
            if embedder is None:
                embedder = enc
            if chunks is None:
                chunks = load_chunks(enc.count_tokens, args.corpus)
        if graph is None and args.config in (
            "E4",
            "E5",
            "E6",
            "E7",
            "E8",
            "E9",
            "E10",
            "E11",
            "E12",
        ):
            graph = load_graph(args.corpus)
        if args.config in ("E1", "E2", "E3", "E4"):
            reranker = None  # recorded only when used
        elif reranker is None:
            from luatgt.retrieval.rerank import (
                BgeReranker,
                CachedReranker,
                OnnxReranker,
            )

            cache = Path("data/processed/e/rerank-cache.json")
            inner = (
                OnnxReranker(Path("models/onnx/bge-reranker-v2-m3") / args.onnx)
                if args.onnx
                else BgeReranker()
            )
            reranker = CachedReranker(inner, cache)  # keyed by name: no mixing
        records = None
        if args.config in ("E6", "E7", "E8", "E9", "E10", "E11", "E12"):
            from luatgt.ingest.extract import load_violations
            from luatgt.ingest.subject import with_subjects

            records = load_violations(args.violations)
            if not records:  # would silently turn off lookup and the E9 filter
                print(f"{args.violations}: no violation records", file=sys.stderr)
                return 1
            records = with_subjects(records, chunks)  # as the API's pipeline
        answerer = E(
            args.config,
            chat,
            embedder,
            chunks,
            graph=graph,
            reranker=reranker,
            cache_dir=Path("data/processed/e"),
            k_context=k_context,
            k_retrieve=K_RETRIEVE,
            records=records,
            lookup=args.lookup,
            corpus_ids=set(corpus),
            refuse_below=args.refuse_below,
            retrieve_with=args.retrieve_with,
            rerank_with=args.rerank_with or "question",  # E1–E9 ignore it
            rerank_pool=args.rerank_pool,
        )
        if records is not None:
            from luatgt.generation.prompts import RECORDS_VERSION
            from luatgt.retrieval.query_understanding import (
                PROMPT_VERSION as QU_VERSION,
            )

            extra = {
                "lookup": args.lookup,
                "refuse_below": args.refuse_below,
                "retrieve_with": args.retrieve_with
                if args.config in ("E8", "E9", "E10", "E11", "E12")
                else None,
                "rerank_with": args.rerank_with
                if args.config in ("E10", "E11", "E12")
                else None,
                "rerank_pool": answerer.pipeline.rerank_pool,  # E12 sets its own
                "records_version": RECORDS_VERSION,
                "qu_prompt_version": QU_VERSION,
                "violations": args.violations.as_posix(),
                "violations_sha256": hashlib.sha256(
                    args.violations.read_bytes()
                ).hexdigest(),
            }

    current = args.current or max(s.as_of for s in everything)
    now = datetime.now(UTC)
    run_id = f"{args.config}-{args.split}-{now:%Y%m%dT%H%M%SZ}"
    out = args.reports / run_id
    if out.exists():
        print(f"{out}: exists; never overwrite a run's report", file=sys.stderr)
        return 1
    results = run(samples, answerer, corpus, current, k_context)
    summary = summarize(results, SEED)
    record = {
        "run_id": run_id,
        "config": args.config,
        "split": args.split,
        "commit": commit,
        "dirty": dirty,
        "chat_model": chat.name,
        "embedder": embedder.name if args.config != "B0" and embedder else None,
        "reranker": reranker.name if reranker else None,
        "usage": getattr(chat, "usage", None),  # AzureChat token totals; None for fakes
        "prompt_version": PROMPT_VERSION,
        "dataset": args.dataset.as_posix(),
        "dataset_sha256": sha,
        "corpus": args.corpus.as_posix(),  # gitignored, so the commit does not pin it
        "corpus_sha256": _corpus_sha256(args.corpus),
        "samples": len(samples),
        "ids": sorted(args.ids) if args.ids is not None else None,  # a dev subset
        "current": current.isoformat(),
        "k_context": k_context,
        "k_retrieve": K_RETRIEVE,
        "k_candidates": k_candidates,
        "bootstrap": {"resamples": RESAMPLES, "seed": SEED},
        "created_at": now.isoformat(timespec="seconds"),
        **extra,
    }
    write_report(out, record, results, summary)
    empty = sum(r.empty for r in results)
    if empty:
        print(f"{run_id}: {empty} empty answers", file=sys.stderr)
    acc = summary["all"].get("fine_accuracy", {}).get("point")
    print(f"{out}: {len(results)} samples, fine_accuracy {acc}, {empty} empty")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
