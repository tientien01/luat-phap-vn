"""Real ToolContext parts (plan M9a step 2): Pipeline.rank, behavior matching,
offline history."""

import dataclasses
import json
from collections.abc import Collection, Sequence
from datetime import date
from pathlib import Path
from typing import cast

import numpy as np
import pytest

from luatgt.agent import backends
from luatgt.agent.backends import (
    behavior_matcher,
    offline_history,
    pipeline_context,
)
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Pipeline
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Dense

OLD, NEW = "100/2019/NĐ-CP", "168/2024/NĐ-CP"


class InOrder:
    """Dense fake: every allowed index, in index order."""

    def search(
        self, query: str, k: int, allowed: Collection[int] | None = None
    ) -> list[int]:
        return [i for i in range(10) if allowed is None or i in allowed][:k]


class Reverse:
    name = "reverse"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [float(i) for i in range(len(texts))]  # later text scores higher


def _pipeline(reranker: Reverse | None) -> Pipeline:
    chunks = [
        Chunk("0", "cũ", OLD, (f"{OLD}#D5.K1",), date(2020, 1, 1), date(2025, 1, 1)),
        Chunk("1", "mới a", NEW, (f"{NEW}#D6.K1",), date(2025, 1, 1), None),
        Chunk("2", "mới b", NEW, (f"{NEW}#D6.K2",), date(2025, 1, 1), None),
    ]
    return Pipeline(
        chat=FakeChat(lambda _: REFUSAL),
        chunks=chunks,
        dense=cast(Dense, InOrder()),
        reranker=reranker,
    )


def test_rank_keeps_only_chunks_valid_in_the_period() -> None:
    day = date(2025, 6, 1)
    got = _pipeline(None).rank("q", (day, day), None, 5)
    assert [c.id for c, _ in got] == ["1", "2"]
    assert [s for _, s in got] == [1.0, 0.5]


def test_rank_reranks_and_cuts_to_limit() -> None:
    day = date(2025, 6, 1)
    got = _pipeline(Reverse()).rank("q", (day, day), None, 1)
    assert [c.id for c, _ in got] == ["2"]


def test_rank_period_spanning_both_decrees() -> None:
    got = _pipeline(None).rank("q", (date(2024, 1, 1), date(2025, 6, 1)), None, 5)
    assert [c.id for c, _ in got] == ["0", "1", "2"]


def _violation(pid: str, text: str) -> Violation:
    return Violation(
        pid,
        NEW,
        "car",
        text,
        1,
        2,
        None,
        None,
        None,
        (),
        (pid,),
        date(2025, 1, 1),
        None,
    )


class Vectors:
    name = "vectors"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.array([[float("đèn" in t), float("cồn" in t)] for t in texts])


def test_behavior_matcher_ranks_within_the_pool() -> None:
    red = _violation(f"{NEW}#D6.K5.a", "vượt đèn đỏ")
    alcohol = _violation(f"{NEW}#D6.K9.c", "nồng độ cồn")
    match = behavior_matcher([red, alcohol], Vectors(), None, tokenize=str.split)
    assert match("đèn đỏ", [red, alcohol], 2)[0][0] is red
    assert [r for r, _ in match("đèn đỏ", [alcohol], 2)] == [alcohol]
    assert match("đèn đỏ", [], 2) == []


def test_behavior_matcher_scores_with_reranker() -> None:
    a = _violation(f"{NEW}#D6.K1.a", "đèn a")
    b = _violation(f"{NEW}#D6.K1.b", "đèn b")
    match = behavior_matcher([a, b], Vectors(), Reverse(), tokenize=str.split)
    got = match("đèn", [a, b], 2)
    assert len(got) == 2 and got[0][1] > got[1][1]


def test_offline_history_reads_consolidated_versions(tmp_path: Path) -> None:
    pid = f"{NEW}#D6.K1"
    doc = {
        "versions": [
            {"provision_id": pid, "content": "mới", "valid_from": "2026-08-15",
             "valid_to": None, "amended_by": "238/2026/NĐ-CP"},
            {"provision_id": pid, "content": "cũ", "valid_from": "2025-01-01",
             "valid_to": "2026-08-15", "amended_by": None},
        ]
    }  # fmt: skip
    (tmp_path / "168.json").write_text(json.dumps(doc), encoding="utf-8")
    history = offline_history(tmp_path)
    rows = history(pid)
    assert rows is not None
    assert [r["content"] for r in rows] == ["cũ", "mới"]
    assert history(f"{NEW}#D99") is None


class Named(Reverse):
    def __init__(self, name: str) -> None:
        self.name, self.calls = name, 0

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        self.calls += 1
        return super().score(query, texts)


@pytest.mark.parametrize("split", [True, False])
def test_the_agent_uses_its_own_reranker_when_it_has_one(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, split: bool
) -> None:
    # decision 0007: a small model on the fast path, bge in the agent and /mcp
    monkeypatch.setattr(backends, "MATCH_CACHE", tmp_path / "absent")
    fast, agent = Named("small"), Named("bge")
    pipeline = _pipeline(fast)
    pipeline.dense.embedder = Vectors()
    pipeline.records = [_violation(f"{NEW}#D6.K1", "vượt đèn đỏ")]
    pipeline.earliest = date(2020, 1, 1)
    pipeline.agent_reranker = agent if split else None
    ctx = pipeline_context(pipeline, lambda _: None)
    day = date(2025, 6, 1)
    assert ctx.match is not None and ctx.search is not None
    ctx.match("vượt đèn đỏ", pipeline.records, 1)
    ctx.search("vượt đèn đỏ", (day, day), None, 2)
    assert (fast.calls, agent.calls) == ((0, 2) if split else (2, 0))
    pipeline.refuse_below, pipeline.agent_refuse_below = 0.9, 0.5
    if split:  # each threshold stays with its model's score scale
        fresh = dataclasses.replace(pipeline)
        assert (fresh.refuse_below, fresh.for_agent.refuse_below) == (0.9, 0.5)
        assert fresh.for_agent is fresh.for_agent  # no new index per request
    pipeline.rank("vượt đèn đỏ", (day, day), None, 2)  # the pipeline keeps its own
    assert (fast.calls, agent.calls) == ((1, 2) if split else (3, 0))
