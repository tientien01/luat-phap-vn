"""Acceptance tests for the reranker query option in M7 step 1."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING, cast

import numpy as np
import pytest

from eval.baselines import e as e_module
from eval.baselines.e import CONFIGS, E
from eval.run_eval import main
from luatgt.generation import generate
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Pipeline
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Bm25, Dense

if TYPE_CHECKING:
    from collections.abc import Collection, Sequence
    from pathlib import Path

CURRENT = date(2025, 1, 1)
QUESTION = "Xe máy vượt đèn đỏ bị phạt bao nhiêu?"
REWRITE = "Mức phạt xe máy không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
DECREE = "168/2024/NĐ-CP"
# per-candidate scores by query: question-order 2,0,1; rewrite-order 1,2,0;
# max-order 2,1,0
Q_SCORES = [0.6, 0.2, 0.9]
R_SCORES = [0.1, 0.7, 0.65]
MAX_SCORES = [max(q, r) for q, r in zip(Q_SCORES, R_SCORES, strict=True)]


class Search:
    def __init__(self, ranking: Sequence[int]) -> None:
        self.ranking = ranking

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        return [i for i in self.ranking if allowed is None or i in allowed][:k]


class ScoredReranker:
    """Scores from a (query, candidate index) table; records every query."""

    name = "fixture-reranker"

    def __init__(self, table: dict[str, list[float]]) -> None:
        self.table = table
        self.queries: list[str] = []

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        self.queries.append(query)
        scores = self.table[query]
        return [
            scores[next(i for i in range(3) if f"Quy định {i}" in t)] for t in texts
        ]


def _pipeline(
    table: dict[str, list[float]],
    *,
    rewrite: str | None = REWRITE,
    rerank_with: str = "question",
    refuse_below: float | None = None,
) -> tuple[Pipeline, ScoredReranker]:
    chunks = [
        Chunk(
            str(i), f"Quy định {i}", DECREE, (f"{DECREE}#D7.K{i + 1}",), CURRENT, None
        )
        for i in range(3)
    ]
    understanding = json.dumps({"intent": "rule_question", "rewritten_query": rewrite})
    reranker = ScoredReranker(table)
    kwargs = {} if rerank_with == "question" else {"rerank_with": rerank_with}
    pipeline = Pipeline(
        chat=FakeChat(lambda _: REFUSAL),
        chunks=chunks,
        dense=cast(Dense, Search([0, 1, 2])),
        bm25=cast("Bm25 | None", None),
        reranker=reranker,
        understand_chat=None if rewrite is None else FakeChat(lambda _: understanding),
        refuse_below=refuse_below,
        **kwargs,  # type: ignore[arg-type]
    )
    return pipeline, reranker


TABLE = {QUESTION: Q_SCORES, REWRITE: R_SCORES}


def _order(result: generate.Generated) -> list[str]:
    return [c.id for c in result.ranked]


def test_rerank_with_modes_and_default() -> None:
    # Contract 1: RERANK_WITH, field default.
    assert generate.RERANK_WITH == ("question", "rewritten", "max")
    pipeline, _ = _pipeline(TABLE)
    assert pipeline.rerank_with == "question"


def test_rerank_with_rejects_unknown_mode() -> None:
    # Contract 1: ValueError like retrieve_with.
    pipeline, _ = _pipeline(TABLE)

    with pytest.raises(ValueError):
        replace(pipeline, rerank_with="unknown").answer(QUESTION, CURRENT)


def test_question_mode_reranks_only_the_question() -> None:
    # Contract 2: default behaviour is unchanged.
    pipeline, reranker = _pipeline(TABLE)

    result = pipeline.answer(QUESTION, CURRENT)

    assert set(reranker.queries) == {QUESTION}
    assert _order(result) == ["2", "0", "1"]
    assert result.top_score == pytest.approx(0.9)


def test_rewritten_mode_orders_by_rewrite_scores() -> None:
    # Contract 3.
    pipeline, reranker = _pipeline(TABLE, rerank_with="rewritten")

    result = pipeline.answer(QUESTION, CURRENT)

    assert REWRITE in reranker.queries
    assert _order(result) == ["1", "2", "0"]
    assert result.top_score == pytest.approx(max(R_SCORES))


def test_max_mode_takes_the_best_score_per_candidate() -> None:
    # Contract 4.
    pipeline, reranker = _pipeline(TABLE, rerank_with="max")

    result = pipeline.answer(QUESTION, CURRENT)

    assert {QUESTION, REWRITE} <= set(reranker.queries)
    assert _order(result) == ["2", "1", "0"]
    assert result.top_score == pytest.approx(max(MAX_SCORES))


@pytest.mark.parametrize("mode", ["rewritten", "max"])
@pytest.mark.parametrize("rewrite", [None, QUESTION], ids=["no-understanding", "same"])
def test_rerank_falls_back_to_question(mode: str, rewrite: str | None) -> None:
    # Contract 5.
    table = {QUESTION: Q_SCORES}
    baseline, _ = _pipeline(table, rewrite=rewrite)
    pipeline, reranker = _pipeline(table, rewrite=rewrite, rerank_with=mode)

    result = pipeline.answer(QUESTION, CURRENT)

    assert set(reranker.queries) == {QUESTION}
    expected = baseline.answer(QUESTION, CURRENT)
    assert _order(result) == _order(expected)
    assert result.top_score == expected.top_score


def test_refusal_uses_the_rerank_score() -> None:
    # Contract 6: question scores < 0.5, one rewrite score >= 0.5.
    table = {QUESTION: [0.3, 0.2, 0.1], REWRITE: [0.1, 0.8, 0.2]}
    question, _ = _pipeline(table, refuse_below=0.5)
    rewritten, _ = _pipeline(table, refuse_below=0.5, rerank_with="rewritten")

    refused = question.answer(QUESTION, CURRENT)
    answered = rewritten.answer(QUESTION, CURRENT)

    assert refused.refusal == "low_score"
    assert answered.refusal is None
    assert answered.top_score == pytest.approx(0.8)


# --- eval wiring (contract 7, 8) ---------------------------------------------


class FixedEmbedder:
    name = "fixture-embedder"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.array([(1.0, 0.0) for _ in texts], dtype=np.float32)


class FixedReranker:
    name = "fixture-reranker"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [0.9] * len(texts)


def _record() -> Violation:
    pid = f"{DECREE}#D7.K4.a"
    return Violation(
        provision_id=pid,
        document_id=DECREE,
        vehicle_type="motorbike",
        behavior_text="Không giảm tốc độ",
        fine_min=800_000,
        fine_max=1_000_000,
        suspension_min_months=None,
        suspension_max_months=None,
        points_deducted=None,
        other_penalties=(),
        source_ids=(pid,),
        valid_from=CURRENT,
        valid_to=None,
    )


def _build(name: str, **kwargs: str) -> E:
    record = _record()
    chunk = Chunk(
        record.provision_id, "Không giảm tốc độ", DECREE, (record.provision_id,),
        CURRENT, None,
    )  # fmt: skip
    return E(
        name,
        FakeChat(lambda _: REFUSAL),
        FixedEmbedder(),
        [chunk],
        graph={},
        reranker=FixedReranker(),
        records=[record],
        corpus_ids={record.provision_id},
        **kwargs,  # type: ignore[arg-type]
    )


def test_e10_follows_e9_and_precedes_e11() -> None:
    # Contract 7 (E11 added after E10 in tests/test_m7_e11.py).
    assert CONFIGS[CONFIGS.index("E9") :][:3] == ("E9", "E10", "E11")
    assert e_module.E10_RERANK_WITH in generate.RERANK_WITH


def test_e10_builds_the_rerank_variant() -> None:
    # Contract 7.
    pipeline = _build("E10").pipeline

    assert pipeline.vehicle_filter is True
    assert pipeline.retrieve_with == "both"
    assert pipeline.rerank_with == e_module.E10_RERANK_WITH


def test_e10_accepts_rerank_with_keyword() -> None:
    # Contract 7: E accepts rerank_with, and E10 uses it.
    other = next(m for m in generate.RERANK_WITH if m != e_module.E10_RERANK_WITH)

    assert _build("E10", rerank_with=other).pipeline.rerank_with == other


@pytest.mark.parametrize("name", [c for c in CONFIGS if c not in ("E10", "E11", "E12")])
def test_earlier_configs_always_rerank_with_the_question(name: str) -> None:
    # Contract 7: E1-E9 ignore rerank_with.
    assert _build(name, rerank_with="max").pipeline.rerank_with == "question"


def _args(tmp_path: Path, *extra: str, split: str = "test") -> list[str]:
    return [
        "--config", "E10", "--split", split,
        "--dataset", str(tmp_path / "missing.jsonl"),
        "--reports", str(tmp_path / "reports"),
        *extra,
    ]  # fmt: skip


def test_run_eval_accepts_e10_and_rerank_with(tmp_path: Path) -> None:
    # Contract 8: argparse accepts them (a missing dataset then returns 1,
    # whereas an argparse rejection would raise SystemExit).
    for mode in generate.RERANK_WITH:
        assert main(_args(tmp_path, "--rerank-with", mode, split="dev")) == 1


def test_run_eval_rejects_unknown_rerank_with(tmp_path: Path) -> None:
    # Contract 8: choices are question|rewritten|max.
    with pytest.raises(SystemExit):
        main(_args(tmp_path, "--rerank-with", "unknown", split="dev"))


def test_run_eval_test_split_requires_default_rerank_with(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Contract 8: test runs only the variant dev picked (SPEC §11.4).
    other = next(m for m in generate.RERANK_WITH if m != e_module.E10_RERANK_WITH)
    chat = FakeChat(lambda _: REFUSAL)

    code = main(_args(tmp_path, "--rerank-with", other), chat=chat)

    assert code == 1
    assert "--rerank-with" in capsys.readouterr().err
    assert chat.calls == []
    assert not (tmp_path / "reports").exists()


def test_rerank_pool_scores_only_the_top_fused_hits() -> None:
    # plan m8-rule-sanction-and-backlog A1: rerank cost grows with the pool.
    pipeline, reranker = _pipeline(TABLE)
    seen: list[int] = []
    score = reranker.score
    reranker.score = lambda q, texts: seen.append(len(texts)) or score(q, texts)  # type: ignore[method-assign]

    result = replace(pipeline, rerank_pool=2, k_context=2).answer(QUESTION, CURRENT)

    assert seen == [2]
    # fused 0,1 reranked by question scores (0.6, 0.2); 2 kept after, unscored
    assert _order(result) == ["0", "1", "2"]
    assert result.top_score == pytest.approx(0.6)


def test_rerank_pool_below_k_context_is_rejected() -> None:
    pipeline, _ = _pipeline(TABLE)
    with pytest.raises(ValueError, match="rerank_pool"):
        replace(pipeline, rerank_pool=pipeline.k_context - 1)
