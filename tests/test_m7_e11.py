"""Acceptance tests for E11: compare questions without a date span the corpus
(user decision 2026-12-08, plan M7 #8, SPEC US-03 "change over time")."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from typing import TYPE_CHECKING, cast

import pytest
from test_m6a_api_int8 import serving_models  # noqa: F401
from test_m7_step1 import Search, _build

from eval.baselines import e as e_module
from eval.baselines.e import CONFIGS
from eval.run_eval import main
from luatgt.api import main as api
from luatgt.generation import generate
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Pipeline
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Bm25, Dense

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

CURRENT = date(2025, 6, 1)
EARLIEST = date(2020, 1, 1)
COMPARE = "Mức phạt hiện nay và trước đây đối với vượt đèn đỏ thay đổi như thế nào?"
DATED = "Mức phạt vượt đèn đỏ từ năm 2021 tới nay thay đổi như thế nào?"
DOC = "100/2019/NĐ-CP"
NEW = "168/2024/NĐ-CP"


def _pipeline(intent: str = "compare_over_time", **kwargs: object) -> Pipeline:
    chunks = [
        Chunk("old", "Quy định cũ", DOC, (f"{DOC}#D1",), EARLIEST, date(2025, 1, 1)),
        Chunk("new", "Quy định mới", NEW, (f"{NEW}#D1",), date(2025, 1, 1), None),
    ]
    understanding = json.dumps({"intent": intent, "rewritten_query": COMPARE})
    return Pipeline(
        chat=FakeChat(lambda _: REFUSAL),
        chunks=chunks,
        dense=cast(Dense, Search([0, 1])),
        bm25=cast("Bm25 | None", None),
        understand_chat=FakeChat(lambda _: understanding),
        temporal=True,
        **{"earliest": EARLIEST, **kwargs},  # type: ignore[arg-type]
    )


def _ids(result: generate.Generated) -> set[str]:
    return {c.id for c in result.ranked}


# --- has_date ----------------------------------------------------------------


@pytest.mark.parametrize(
    "question",
    [
        "Mức phạt ngày 5/3/2021 là bao nhiêu?",
        "Mức phạt tháng 3/2021 là bao nhiêu?",
        "Mức phạt năm 2020 là bao nhiêu?",
        "Mức phạt từ 2022 tới nay thay đổi ra sao?",
        "MỨC PHẠT NĂM 2020 LÀ BAO NHIÊU?",
    ],
)
def test_has_date_true_for_dates_question_period_reads(question: str) -> None:
    # Contract 1.
    from luatgt.retrieval.temporal import has_date

    assert has_date(question) is True


@pytest.mark.parametrize(
    "question",
    [
        COMPARE,
        "Mức phạt theo Nghị định 100/2019/NĐ-CP thay đổi thế nào?",
        "Mức phạt theo Luật Trật tự, an toàn giao thông đường bộ năm 2024?",
    ],
)
def test_has_date_false_without_a_date(question: str) -> None:
    # Contract 1: document names are not dates.
    from luatgt.retrieval.temporal import has_date

    assert has_date(question) is False


# --- period ------------------------------------------------------------------


def test_compare_period_defaults_off() -> None:
    # Contract 2.
    assert _pipeline().compare_period is False


def test_compare_question_without_date_spans_earliest_to_current() -> None:
    # Contract 2: period (earliest, current); old versions stay candidates.
    result = _pipeline(compare_period=True).answer(COMPARE, CURRENT)

    assert result.period == (EARLIEST, CURRENT)
    assert result.refusal != "out_of_range"
    assert _ids(result) == {"old", "new"}


def test_without_compare_period_old_versions_are_filtered_out() -> None:
    # Contract 2: today's behaviour is unchanged.
    result = _pipeline().answer(COMPARE, CURRENT)

    assert result.period == (CURRENT, CURRENT)
    assert _ids(result) == {"new"}


@pytest.mark.parametrize(
    ("make", "question", "as_of", "period"),
    [
        (lambda: _pipeline("fine_lookup", compare_period=True), COMPARE, None,
         (CURRENT, CURRENT)),
        (lambda: _pipeline(compare_period=True), DATED, None,
         (date(2021, 1, 1), CURRENT)),
        (lambda: _pipeline(compare_period=True), COMPARE, date(2022, 3, 1),
         (date(2022, 3, 1), date(2022, 3, 1))),
        (lambda: _pipeline(compare_period=True, earliest=None), COMPARE, None,
         (CURRENT, CURRENT)),
    ],
    ids=["other-intent", "dated-question", "explicit-as-of", "no-earliest"],
)  # fmt: skip
def test_period_unchanged_in_every_other_case(
    make: Callable[[], Pipeline],
    question: str,
    as_of: date | None,
    period: tuple[date, date],
) -> None:
    # Contract 2.
    assert make().answer(question, CURRENT, as_of).period == period


# --- config ------------------------------------------------------------------


def test_e11_follows_e10() -> None:
    # Contract 3.
    assert CONFIGS[CONFIGS.index("E10") :][:2] == ("E10", "E11")


def test_e11_builds_e10_settings_with_compare_period() -> None:
    # Contract 3.
    pipeline = _build("E11").pipeline
    e10 = _build("E10").pipeline

    assert pipeline.compare_period is True
    assert pipeline.rerank_with == e_module.E10_RERANK_WITH == "rewritten"
    assert pipeline.retrieve_with == e10.retrieve_with
    assert pipeline.vehicle_filter is True
    assert pipeline.earliest is not None
    assert replace(pipeline, compare_period=False).compare_period is False


@pytest.mark.parametrize("name", CONFIGS[: CONFIGS.index("E11")])
def test_other_configs_do_not_compare_period(name: str) -> None:
    # Contract 3.
    assert _build(name).pipeline.compare_period is False


def test_e12_adds_the_rerank_pool_to_e11() -> None:
    # plan m8-rule-sanction-and-backlog A1: E12 = E11 + rerank top 10 only.
    e11, e12 = _build("E11").pipeline, _build("E12").pipeline
    assert e11.rerank_pool is None and e12.rerank_pool == 10
    assert e12.compare_period is True
    for f in ("rerank_with", "retrieve_with", "vehicle_filter", "k_context"):
        assert getattr(e12, f) == getattr(e11, f)


# --- run_eval ----------------------------------------------------------------


def _args(tmp_path: Path, *extra: str, split: str = "test") -> list[str]:
    return [
        "--config", "E11", "--split", split,
        "--dataset", str(tmp_path / "missing.jsonl"),
        "--reports", str(tmp_path / "reports"),
        *extra,
    ]  # fmt: skip


def test_run_eval_accepts_e11_and_rerank_with(tmp_path: Path) -> None:
    # Contract 4: a missing dataset returns 1; argparse rejection would raise.
    for mode in generate.RERANK_WITH:
        assert main(_args(tmp_path, "--rerank-with", mode, split="dev")) == 1


def test_run_eval_e11_test_split_requires_default_rerank_with(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Contract 4: test runs only the variant dev picked (SPEC §11.4).
    other = next(m for m in generate.RERANK_WITH if m != e_module.E10_RERANK_WITH)
    chat = FakeChat(lambda _: REFUSAL)

    code = main(_args(tmp_path, "--rerank-with", other), chat=chat)

    assert code == 1
    assert "--rerank-with" in capsys.readouterr().err
    assert chat.calls == []
    assert not (tmp_path / "reports").exists()


@pytest.mark.usefixtures("serving_models")
def test_api_serves_e12() -> None:
    # Contract 5 (E11) + plan m8-rule-sanction-and-backlog A1 (E12).
    pipeline = api.build_pipeline()
    assert pipeline.compare_period is True
    assert pipeline.rerank_pool == 10
