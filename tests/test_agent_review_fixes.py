"""Regression tests for the step 2 review findings (plan M9a step 2e)."""

import copy
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any, cast

import numpy as np
import pytest

from luatgt.agent.backends import behavior_matcher, offline_history
from luatgt.agent.tools import ToolContext, call, violation_id
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Pipeline
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Dense

D168 = "168/2024/NĐ-CP"
DAY = date(2025, 6, 1)


def _record(point: str, fine: int | None = 1_000_000) -> Violation:
    pid = f"{D168}#D6.K1.{point}"
    return Violation(
        pid, D168, "car", f"hành vi {point}", fine, fine, None, None, None, (), (pid,),
        date(2025, 1, 1), None,
    )  # fmt: skip


def _ctx(records: Sequence[Violation], match: Any = None) -> ToolContext:
    return ToolContext(
        records=records,
        history=lambda _: None,
        earliest=date(2016, 8, 1),
        current=DAY,
        match=match or (lambda text, pool, limit: [(r, 1.0) for r in pool][:limit]),
        search=lambda *_: [],
    )


@pytest.mark.parametrize("args", [["a"], None, 5, b"{}", ("q",)])
def test_call_never_raises_on_non_object_arguments(args: object) -> None:
    env = call(_ctx([]), "resolve_date", args)
    assert env.status == "error" and env.hint


def test_call_survives_deeply_nested_json() -> None:
    env = call(_ctx([]), "resolve_date", "[" * 100_000 + "]" * 100_000)
    assert env.status == "error"


def test_call_turns_a_backend_failure_into_an_error_envelope() -> None:
    def broken(*_: Any) -> list[Any]:
        raise RuntimeError("reranker down")

    env = call(
        _ctx([_record("a")], broken),
        "lookup_violation",
        {"behaviors": ["x"], "as_of": DAY.isoformat()},
    )
    assert env.status == "error"
    assert "reranker down" not in (env.hint or "")  # no internals to a client


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("compute_total_fine", {"result_ids": ["x" * 201], "as_of": "2025-06-01"}),
        ("finish", {"type": "answer", "text": "", "rows": ["x" * 201]}),
        ("finish", {"type": "answer", "text": "", "citations": ["x" * 201]}),
    ],
)
def test_id_lists_are_bounded(tool: str, args: dict[str, Any]) -> None:
    assert call(_ctx([]), tool, args).status == "error"


def test_total_names_rows_without_a_fine() -> None:
    warning, fined = _record("a", None), _record("b")
    env = call(
        _ctx([warning, fined]),
        "compute_total_fine",
        {
            "result_ids": [violation_id(warning), violation_id(fined)],
            "as_of": "2025-06-01",
        },
    )
    assert env.status == "ok"
    assert env.data["no_fine"] == [violation_id(warning)]
    assert env.data["fine_min"] == 1_000_000


def test_offline_history_refuses_a_missing_folder(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        offline_history(tmp_path / "absent")


class Vectors:
    name = "vectors"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.ones((len(texts), 2))


def test_matcher_accepts_equal_records_that_are_other_objects() -> None:
    records = [_record("a"), _record("b")]
    match = behavior_matcher(records, Vectors(), None, tokenize=str.split)
    reloaded = copy.deepcopy(records)
    assert len(match("hành vi", reloaded, 5)) == 2


class InOrder:
    def search(self, query: str, k: int, allowed: Any = None) -> list[int]:
        return [i for i in range(30) if allowed is None or i in allowed][:k]


class Flat:
    name = "flat"

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [0.5] * len(texts)


def test_rank_returns_limit_even_when_rerank_pool_is_smaller() -> None:
    chunks = [
        Chunk(str(i), f"t{i}", D168, (f"{D168}#D6.K{i + 1}",), date(2025, 1, 1), None)
        for i in range(25)
    ]
    pipe = Pipeline(
        chat=FakeChat(lambda _: REFUSAL),
        chunks=chunks,
        dense=cast(Dense, InOrder()),
        reranker=Flat(),
        rerank_pool=10,
    )
    assert len(pipe.rank("q", (DAY, DAY), None, 20)) == 20
    assert len(replace(pipe, rerank_pool=None).rank("q", (DAY, DAY), None, 20)) == 20
