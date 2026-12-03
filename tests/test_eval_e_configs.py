"""Acceptance tests for the M4 E1–E5 ablation configurations."""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from math import cos, sin
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pytest

from eval.baselines import Answer, Passage
from eval.baselines.b1 import B1
from eval.run_eval import main, run, score
from eval.schema import Sample, dump_samples
from luatgt.llm import FakeChat

if TYPE_CHECKING:
    from luatgt.ingest.index import Chunk

CURRENT = date(2026, 12, 2)
HISTORICAL = date(2020, 6, 19)
NEW_DECREE = date(2025, 1, 1)
D100 = "100/2019/NĐ-CP"
D168 = "168/2024/NĐ-CP"
QUESTION = "Ngày 19/06/2020, không chấp hành hiệu lệnh của người điều khiển giao thông thì bị phạt bao nhiêu?"
VIOLATION = "Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;"
SAMPLE = Sample(
    "m4-b-01",
    QUESTION,
    HISTORICAL,
    (f"{D100}#D6.K4.g",),
    "Bị phạt tiền.",
    "B",
    "motorbike",
    "dev",
    "colloquial",
)


class FixedEmbedder:
    name = "fixture-embedder"

    def __init__(self, vectors: dict[str, tuple[float, float]] | None = None) -> None:
        self.vectors = vectors or {}

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.array(
            [self.vectors.get(text, (1.0, 0.0)) for text in texts], dtype=np.float32
        )


class LookupReranker:
    name = "fixture-reranker"

    def __init__(self, scores: dict[str, float]) -> None:
        self.scores = scores

    def score(self, query: str, texts: Sequence[str]) -> list[float]:
        return [self.scores[text] for text in texts]


def _chunk(pid: str, text: str, start: date, end: date | None = None) -> Chunk:
    from luatgt.ingest.index import Chunk

    return Chunk(
        f"{pid}@{start.isoformat()}", text, pid.split("#")[0], (pid,), start, end
    )


def _passage(chunk: Chunk) -> Passage:
    return Passage(
        chunk.text,
        chunk.document_id,
        chunk.provision_ids,
        chunk.valid_from,
        chunk.valid_to,
    )


def _numbered_chunks(count: int) -> list[Chunk]:
    return [
        _chunk(f"{D168}#D6.K{number}", f"Hành vi số {number:02}.", NEW_DECREE)
        for number in range(1, count + 1)
    ]


def _assert_prompt_context(
    chat: FakeChat, included: Sequence[Chunk], excluded: Sequence[Chunk]
) -> None:
    (prompt,) = chat.calls
    user_text = next(
        message["content"] for message in prompt if message["role"] == "user"
    )
    positions = [user_text.index(chunk.text) for chunk in included]
    assert positions == sorted(positions)
    assert all(chunk.text not in user_text for chunk in excluded)


@pytest.fixture
def cli_paths(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path, Path]:
    # Isolate the default embedding cache and every CLI output under tmp_path.
    monkeypatch.chdir(tmp_path)
    corpus = tmp_path / "consolidated"
    corpus.mkdir()
    # The CLI hashes the consolidated corpus even when tests inject chunks.
    (corpus / "168-2024.json").write_text(
        json.dumps(
            {"document_id": D168, "provisions": [], "versions": [], "problems": []}
        ),
        encoding="utf-8",
    )
    return tmp_path / "questions.jsonl", corpus, tmp_path / "reports"


def _cli_args(config: str, paths: tuple[Path, Path, Path]) -> list[str]:
    dataset, corpus, reports = paths
    return [
        "--config",
        config,
        "--split",
        "dev",
        "--dataset",
        str(dataset),
        "--corpus",
        str(corpus),
        "--reports",
        str(reports),
        "--current",
        CURRENT.isoformat(),
    ]


def test_passage_accepts_intervals_and_preserves_b1_defaults() -> None:
    # M4 acceptance criterion 22; Interfaces (steps 3–7), Passage and B1 compatibility.
    ids = SAMPLE.gold_provision_ids
    legacy = Passage(VIOLATION, D100, ids)
    assert legacy.valid_from is None and legacy.valid_to is None
    dated = Passage(VIOLATION, D100, ids, valid_from=HISTORICAL, valid_to=NEW_DECREE)
    assert (dated.valid_from, dated.valid_to) == (HISTORICAL, NEW_DECREE)
    b1 = B1(FakeChat(lambda _: SAMPLE.gold_answer), FixedEmbedder(), [legacy])
    assert b1.answer(SAMPLE, CURRENT).retrieved == (legacy,)


def test_e1_retrieves_dense_top_ten_with_intervals_and_prompts_with_top_five(
    tmp_path: Path,
) -> None:
    # M4 acceptance criterion 23; SPEC §11.3 and Interfaces (steps 3–7), E1.
    from eval.baselines.e import E

    ranked = _numbered_chunks(12)
    ranked[0] = replace(ranked[0], valid_to=CURRENT)
    vectors = {chunk.text: (cos(i / 12), sin(i / 12)) for i, chunk in enumerate(ranked)}
    chat = FakeChat(lambda _: SAMPLE.gold_answer)
    e1 = E(
        "E1",
        chat,
        FixedEmbedder(vectors),
        list(reversed(ranked)),
        cache_dir=tmp_path,
        tokenize=str.split,
    )

    assert e1.answer(SAMPLE, CURRENT).retrieved == tuple(map(_passage, ranked[:10]))
    _assert_prompt_context(chat, ranked[:5], ranked[5:])


def test_e3_filters_by_question_period_while_e2_keeps_both_versions(
    tmp_path: Path,
) -> None:
    # M4 acceptance criterion 24; SPEC §11.3 and M4 Decisions, E3 parses the question.
    from eval.baselines.e import E

    old = _chunk(
        SAMPLE.gold_provision_ids[0], f"g) {VIOLATION}", date(2020, 1, 1), NEW_DECREE
    )
    new = _chunk(f"{D168}#D7.K7.d", f"d) {VIOLATION}", NEW_DECREE)
    sample = replace(SAMPLE, as_of=CURRENT)
    chat, embedder = FakeChat(lambda _: SAMPLE.gold_answer), FixedEmbedder()
    e2 = E("E2", chat, embedder, [new, old], cache_dir=tmp_path, tokenize=str.split)
    e3 = E("E3", chat, embedder, [new, old], cache_dir=tmp_path, tokenize=str.split)

    assert set(e2.answer(sample, CURRENT).retrieved) == {_passage(old), _passage(new)}
    assert e3.answer(sample, CURRENT).retrieved == (_passage(old),)


def test_e4_adds_reference_expansion_to_context_only(tmp_path: Path) -> None:
    # M4 acceptance criterion 25; SPEC §11.3 and M4 Decisions, expansion is context only.
    from eval.baselines.e import E

    hit = _chunk(f"{D168}#D6.K5.e", "Lắp còi hụ trái quy định;", NEW_DECREE)
    supplement = _chunk(
        f"{D168}#D6.K15.a",
        "Thực hiện hành vi quy định tại điểm e khoản 5 Điều này còn bị tịch thu "
        "thiết bị phát tín hiệu ưu tiên lắp đặt, sử dụng trái quy định;",
        NEW_DECREE,
    )
    ranked = [hit, *_numbered_chunks(10), supplement]
    graph = {hit.provision_ids[0]: [(supplement.provision_ids[0], NEW_DECREE, None)]}
    # Use a paraphrase with no shared tokens so BM25 leaves the fixture order intact.
    sample = replace(SAMPLE, question="Mức phạt khi gắn kèn hú?")
    chat = FakeChat(lambda _: sample.gold_answer)
    e4 = E(
        "E4",
        chat,
        FixedEmbedder(),
        ranked,
        graph=graph,
        cache_dir=tmp_path,
        tokenize=str.split,
    )

    assert e4.answer(sample, CURRENT).retrieved == tuple(map(_passage, ranked[:10]))
    _assert_prompt_context(chat, [*ranked[:5], supplement], ranked[5:-1])


def test_e5_reranks_candidates_before_retrieval_and_context_cutoffs(
    tmp_path: Path,
) -> None:
    # M4 acceptance criterion 26; SPEC §11.3 and Interfaces (steps 3–7), E5 reranks all candidates.
    from eval.baselines.e import E

    chunks = _numbered_chunks(12)
    scores = {chunk.text: float(index) for index, chunk in enumerate(chunks)}
    sample = replace(SAMPLE, question="Mức phạt là bao nhiêu?")
    chat = FakeChat(lambda _: sample.gold_answer)
    e5 = E(
        "E5",
        chat,
        FixedEmbedder(),
        chunks,
        reranker=LookupReranker(scores),
        cache_dir=tmp_path,
        tokenize=str.split,
    )

    ranked = list(reversed(chunks))
    assert e5.answer(sample, CURRENT).retrieved == tuple(map(_passage, ranked[:10]))
    _assert_prompt_context(chat, ranked[:5], ranked[5:])


def test_e3_cli_records_config_and_scores_passage_intervals_at_sample_as_of(
    cli_paths: tuple[Path, Path, Path],
) -> None:
    # M4 acceptance criterion 27; SPEC §§11.2–11.4 and Interfaces (steps 3–7), run_eval.
    dataset, _, reports = cli_paths
    sample = replace(
        SAMPLE,
        question="Từ 01/01/2020 đến nay, mức phạt thay đổi thế nào?",
        as_of=NEW_DECREE,
    )
    dump_samples([sample], dataset)
    pid = f"{D168}#D6.K5.e"
    chunks = [
        _chunk(
            SAMPLE.gold_provision_ids[0],
            f"g) {VIOLATION}",
            date(2020, 1, 1),
            NEW_DECREE,
        ),
        _chunk(pid, f"e) {VIOLATION}", NEW_DECREE),
        _chunk(
            f"{D168}#D6.K15.a",
            "Tịch thu thiết bị phát tín hiệu ưu tiên;",
            date(2026, 7, 1),
        ),
    ]

    assert (
        main(
            _cli_args("E3", cli_paths),
            chat=FakeChat(lambda _: sample.gold_answer),
            embedder=FixedEmbedder(),
            chunks=chunks,
            graph={},
        )
        == 0
    )
    (record_path,) = reports.glob("*/run.json")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert (record["config"], record["reranker"], record["k_candidates"]) == (
        "E3",
        None,
        30,
    )
    (row,) = (
        (record_path.parent / "results.jsonl").read_text(encoding="utf-8").splitlines()
    )
    result = json.loads(row)
    assert {tuple(ids) for ids in result["retrieved"]} == {
        chunk.provision_ids for chunk in chunks
    }
    assert result["scores"]["temporal_precision"] == pytest.approx(1 / 3)


def test_e5_cli_records_injected_reranker_name(
    cli_paths: tuple[Path, Path, Path],
) -> None:
    # M4 acceptance criterion 28; SPEC §11.4 and Interfaces (steps 3–7), reranker run metadata.
    dataset, _, reports = cli_paths
    dump_samples([SAMPLE], dataset)
    chunk = _chunk(
        SAMPLE.gold_provision_ids[0], VIOLATION, date(2020, 1, 1), NEW_DECREE
    )
    reranker = LookupReranker({chunk.text: 1.0})

    assert (
        main(
            _cli_args("E5", cli_paths),
            chat=FakeChat(lambda _: SAMPLE.gold_answer),
            embedder=FixedEmbedder(),
            chunks=[chunk],
            graph={},
            reranker=reranker,
        )
        == 0
    )
    (record_path,) = reports.glob("*/run.json")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["config"] == "E5"
    assert record["reranker"] == reranker.name


def test_empty_retrieval_scores_zero_except_for_b0() -> None:
    # M4 round 2, accepted review finding 1: distinguish an empty ranking from B0.
    answer = Answer(SAMPLE.gold_answer, ())
    metrics = ("recall@5", "recall@10", "mrr")
    missing = (None, None, None)
    zeros = (0.0, 0.0, 0.0)

    class EmptyAnswerer:
        def __init__(self, name: str) -> None:
            self.name = name

        def answer(self, sample: Sample, current: date) -> Answer:
            return answer

    for name in ("B0", "B1", "E1", "E2", "E3", "E4", "E5", "fixture-retriever"):
        (result,) = run([SAMPLE], EmptyAnswerer(name), {}, CURRENT, k_context=5)
        assert tuple(result.scores[key] for key in metrics) == (
            missing if name == "B0" else zeros
        ), name

    default = score(SAMPLE, answer, {}, k_context=5)
    assert tuple(default.scores[key] for key in metrics) == missing
    for retrieval, expected in ((False, missing), (True, zeros)):
        direct = score(SAMPLE, answer, {}, k_context=5, retrieval=retrieval)
        assert tuple(direct.scores[key] for key in metrics) == expected


def test_cli_accepts_corpus_json_with_empty_versions(
    cli_paths: tuple[Path, Path, Path],
) -> None:
    # M4 round 2, accepted review finding 6: a corpus JSON may have no versions.
    dataset, _, reports = cli_paths
    dump_samples([SAMPLE], dataset)

    assert (
        main(_cli_args("B0", cli_paths), chat=FakeChat(lambda _: SAMPLE.gold_answer))
        == 0
    )
    (results,) = reports.glob("*/results.jsonl")
    assert len(results.read_text(encoding="utf-8").splitlines()) == 1
