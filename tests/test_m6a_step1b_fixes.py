"""Regressions for the M6a step 1b review findings."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import cast

import pytest
from test_m6a_step1b import FixedEmbedder, FixedReranker, Search

from eval import validate_dataset
from eval.run_eval import main as run_eval
from eval.schema import Sample, dump_samples
from luatgt import llm
from luatgt.api import main as api
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Pipeline
from luatgt.ingest import extract, index
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval import embed, expand, rerank
from luatgt.retrieval.hybrid import Dense

CURRENT = date(2025, 1, 1)
DOCUMENT = "168/2024/NĐ-CP"
RED_LIGHT = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
QUESTION = "Xe máy vượt đèn đỏ bị phạt bao nhiêu tiền?"
CAR = Chunk(
    f"{DOCUMENT}#D6.K9.b",
    RED_LIGHT,
    DOCUMENT,
    (f"{DOCUMENT}#D6.K9.b",),
    CURRENT,
    None,
)
MOTORBIKE = Chunk(
    f"{DOCUMENT}#D7.K7.c",
    RED_LIGHT,
    DOCUMENT,
    (f"{DOCUMENT}#D7.K7.c",),
    CURRENT,
    None,
)


def violation(chunk: Chunk, vehicle: str) -> Violation:
    return Violation(
        provision_id=chunk.provision_ids[0],
        document_id=chunk.document_id,
        vehicle_type=vehicle,
        behavior_text=chunk.text,
        fine_min=None,
        fine_max=None,
        suspension_min_months=None,
        suspension_max_months=None,
        points_deducted=None,
        other_penalties=(),
        source_ids=chunk.provision_ids,
        valid_from=chunk.valid_from,
        valid_to=chunk.valid_to,
    )


@pytest.mark.parametrize("keep_candidate", [False, True], ids=["empty", "nonempty"])
def test_empty_candidates_refuse_without_calling_answer_chat(
    keep_candidate: bool,
) -> None:
    # Review task card criterion 1, M6a plan Progress step 1b, SPEC §7.2 step 2a.
    chunks = (CAR, MOTORBIKE) if keep_candidate else (CAR,)
    chat = FakeChat(lambda _: REFUSAL)
    understanding = FakeChat(
        lambda _: '{"intent":"fine_lookup","vehicle_type":"motorbike"}'
    )
    pipeline = Pipeline(
        chat=chat,
        chunks=chunks,
        dense=cast(Dense, Search(range(len(chunks)))),
        records=(violation(CAR, "car"), violation(MOTORBIKE, "motorbike")),
        understand_chat=understanding,
        temporal=True,
        vehicle_filter=True,
        refuse_below=None,
    )

    result = pipeline.answer(QUESTION, CURRENT, as_of=CURRENT)

    if keep_candidate:
        assert result.ranked == (MOTORBIKE,)
        assert chat.calls
    else:
        assert (
            result.text,
            result.refusal,
            result.ranked,
            result.context,
            chat.calls,
        ) == (
            REFUSAL,
            "low_score",
            (),
            (),
            [],
        )


@pytest.mark.parametrize(
    ("config", "empty"),
    [("E6", True), ("E7", True), ("E8", True), ("E9", True), ("E9", False)],
    ids=["E6-empty", "E7-empty", "E8-empty", "E9-empty", "E9-nonempty"],
)
def test_empty_violations_file_exits_before_chat_and_report(
    config: str, empty: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review task card criterion 2, M6a plan Progress step 1b.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    corpus = Path(__file__).resolve().parent / "fixtures" / "eval" / "consolidated"
    dataset = tmp_path / "questions.jsonl"
    reports = tmp_path / "reports"
    violations = tmp_path / "violations.jsonl"
    pid = f"{DOCUMENT}#D7.K4.a"
    fine = "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng"
    answer = f"{fine} [{pid}]."
    sample = Sample(
        "m6a-test-a-01",
        "Ngày 12/08/2025, xe máy không giảm tốc độ khi qua nơi đường giao nhau bị phạt bao nhiêu?",
        date(2025, 8, 12),
        (pid,),
        answer,
        "A",
        "motorbike",
        "test",
        "colloquial",
    )
    dump_samples([sample], dataset)
    chunk = Chunk(pid, fine, DOCUMENT, (pid,), CURRENT, None)
    record = json.dumps(asdict(violation(chunk, "motorbike")), default=date.isoformat)
    violations.write_text("" if empty else record + "\n", encoding="utf-8")
    chat = FakeChat(
        lambda _: '{"intent": "rule_question"}' if not chat.calls else answer
    )

    exit_code = run_eval(
        [
            "--config",
            config,
            "--split",
            "test",
            "--dataset",
            str(dataset),
            "--corpus",
            str(corpus),
            "--reports",
            str(reports),
            "--violations",
            str(violations),
        ],
        chat=chat,
        embedder=FixedEmbedder(),
        chunks=[chunk],
        graph={},
        reranker=FixedReranker(),
    )

    if empty:
        report_files = [path for path in reports.rglob("*") if path.is_file()]
        assert (exit_code, len(chat.calls), report_files) == (1, 0, [])
    else:
        assert exit_code == 0
        assert chat.calls
        assert list(reports.glob("*/run.json"))


class ApiEmbedder(FixedEmbedder):
    def count_tokens(self, text: str) -> int:
        return len(text.split())


def test_api_default_pipeline_uses_e9(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Review task card criterion 3, M6a plan Progress step 1b and Decisions.
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AZURE_OPENAI_ANSWER_DEPLOYMENT", "unit-test")
    monkeypatch.setenv("AZURE_OPENAI_DRAFT_DEPLOYMENT", "unit-test")
    # build_pipeline imports these dependencies locally.
    monkeypatch.setattr(llm, "AzureChat", lambda _: FakeChat(lambda _: REFUSAL))
    monkeypatch.setattr(embed, "BgeM3Embedder", lambda *_: ApiEmbedder())
    monkeypatch.setattr(embed, "OnnxEmbedder", lambda *args, **kwargs: ApiEmbedder())
    monkeypatch.setattr(
        embed, "encode_cached", lambda model, texts, *_: model.encode(texts)
    )
    monkeypatch.setattr(rerank, "BgeReranker", FixedReranker)
    monkeypatch.setattr(rerank, "OnnxReranker", lambda *args, **kwargs: FixedReranker())
    monkeypatch.setattr(index, "load_chunks", lambda *args, **kwargs: [MOTORBIKE])
    monkeypatch.setattr(expand, "load_graph", lambda *args, **kwargs: {})
    monkeypatch.setattr(validate_dataset, "load_corpus", lambda *args, **kwargs: {})
    monkeypatch.setattr(
        extract,
        "load_violations",
        lambda *args, **kwargs: [violation(MOTORBIKE, "motorbike")],
    )

    pipeline = api.build_pipeline()

    assert pipeline.retrieve_with == "both"
    assert pipeline.vehicle_filter is True
