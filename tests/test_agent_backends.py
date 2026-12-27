"""Real ToolContext parts (plan M9a step 2): Pipeline.rank, behavior matching,
offline history."""

import json
from collections.abc import Collection, Sequence
from datetime import date
from pathlib import Path
from typing import cast

import numpy as np

from luatgt.agent.backends import behavior_matcher, offline_history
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
