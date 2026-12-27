"""Acceptance tests for scoring, reports, and the M3 step 8 runner."""

import hashlib
import json
import re
import subprocess
from collections.abc import Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pytest

# isort: split
from eval.report import summarize, write_report
from eval.run_eval import Result, main, run, score

# isort: split
from eval.baselines import Answer, Passage
from eval.metrics.answer import REFUSAL
from eval.metrics.ci import bootstrap_ci
from eval.schema import Sample, dump_samples, load_samples
from eval.validate_dataset import load_corpus

# isort: split
from luatgt.ingest.consolidate import Version
from luatgt.llm import FakeChat

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "eval"
DATASET = FIXTURES / "questions.jsonl"
CORPUS = FIXTURES / "consolidated"
CURRENT = date(2026, 12, 2)
SCORE_KEYS = {
    "fine_accuracy",
    "total_fine_accuracy",  # m9a step 6, Q7 A: None outside group F
    "citation_precision",
    "citation_recall",
    "refusal_correct",
    "recall@5",
    "recall@10",
    "mrr",
    "temporal_precision",
}
REPORT_FILES = {"run.json", "results.jsonl", "summary.json", "report.md"}
RECORD_KEYS = {
    "run_id",
    "config",
    "split",
    "commit",
    "dirty",
    "chat_model",
    "embedder",
    "usage",  # Lead contract change 2026-12-03 (token totals for cost)
    "prompt_version",
    "dataset",
    "dataset_sha256",
    "corpus",
    "corpus_sha256",
    "samples",
    "ids",
    "current",
    "k_context",
    "k_retrieve",
    "reranker",  # Lead contract change 2026-12-03 (M4 E configs)
    "k_candidates",  # Lead contract change 2026-12-03 (M4 E configs)
    "bootstrap",
    "created_at",
}


class ConstantEmbedder:
    name = "fixture-embedder"

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        return np.tile(np.array([1, 0], dtype=np.float32), (len(texts), 1))


@pytest.fixture
def samples() -> dict[str, Sample]:
    return {sample.category: sample for sample in load_samples(DATASET)}


@pytest.fixture
def corpus() -> dict[str, list[Version]]:
    return load_corpus(CORPUS)


@pytest.fixture
def cli_reports(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    git_dir = subprocess.check_output(
        ["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, text=True
    )
    # Keep git metadata available while isolating B1's relative cache path.
    monkeypatch.setenv("GIT_DIR", git_dir.strip())
    monkeypatch.setenv("GIT_WORK_TREE", str(ROOT))
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    monkeypatch.chdir(tmp_path)
    return tmp_path / "reports"


def _result(
    sample: Sample, text: str, scores: dict[str, float | None], *, empty: bool = False
) -> Result:
    return Result(
        sample=sample,
        answer=text,
        citations=(),
        retrieved=(),
        scores=scores,
        empty=empty,
    )


def _passage(*ids: str) -> Passage:
    return Passage("Dừng xe, đỗ xe trên cầu;", ids[0].split("#")[0], ids)


def _args(config: str, split: str, reports: Path, dataset: Path = DATASET) -> list[str]:
    return [
        "--config",
        config,
        "--split",
        split,
        "--dataset",
        str(dataset),
        "--corpus",
        str(CORPUS),
        "--reports",
        str(reports),
    ]


@pytest.mark.parametrize("category", ["A", "B", "C", "D", "E"])
def test_score_fine_accuracy_applies_to_fine_questions(
    samples: dict[str, Sample], category: str
) -> None:
    # SPEC §11.2 and §11.4; M3 Interfaces (step 8), score, line 465.
    sample = samples[category]
    expected = 1.0 if category in "ABC" else None
    assert (
        score(sample, Answer(sample.gold_answer, ()), {}).scores["fine_accuracy"]
        == expected
    )
    if expected is not None:
        assert (
            score(sample, Answer("Phạt 123 đồng.", ()), {}).scores["fine_accuracy"]
            == 0.0
        )
        no_amount = replace(sample, gold_answer="Có xử phạt.")
        assert (
            score(no_amount, Answer("Có xử phạt.", ()), {}).scores["fine_accuracy"]
            is None
        )


@pytest.mark.parametrize(
    ("category", "text", "precision", "recall"),
    [
        (
            "C",
            "điểm g khoản 4 Điều 6 Nghị định 100/2019/NĐ-CP; khoản 2 Điều 10 Luật 36/2024/QH15",
            0.5,
            0.5,
        ),
        ("A", "điểm b khoản 4 Điều 6 Nghị định 168/2024/NĐ-CP", 1.0, 1.0),
        ("B", "điểm d khoản 3 Điều 6 Nghị định 100/2019/NĐ-CP", 1.0, 1.0),
        ("D", "khoản 2 Điều 10 Luật 36/2024/QH15", 1.0, 1.0),
        ("D", "Phải thắt dây đai an toàn.", None, 0.0),
        ("E", "khoản 2 Điều 10 Luật 36/2024/QH15", None, None),
    ],
)
def test_score_citations_for_groups_a_through_d(
    samples: dict[str, Sample],
    category: str,
    text: str,
    precision: float | None,
    recall: float | None,
) -> None:
    # SPEC §11.2; M3 Interfaces (step 8), score, lines 466–467.
    scores = score(samples[category], Answer(text, ()), {}).scores
    assert scores["citation_precision"] == precision
    assert scores["citation_recall"] == recall


@pytest.mark.parametrize("category", ["A", "B", "C", "D", "E"])
def test_score_refusal_correct_for_every_group(
    samples: dict[str, Sample], category: str
) -> None:
    # SPEC §11.2; M3 Interfaces (step 8), score, lines 468–469.
    sample = samples[category]
    refusal = score(sample, Answer(REFUSAL, ()), {}).scores["refusal_correct"]
    answer = score(sample, Answer("Phải thắt dây đai an toàn.", ()), {}).scores[
        "refusal_correct"
    ]
    assert (refusal, answer) == ((1.0, 0.0) if category == "E" else (0.0, 1.0))


def test_score_retrieval_uses_full_ranking_and_skips_missing_inputs(
    samples: dict[str, Sample], corpus: dict[str, list[Version]]
) -> None:
    # SPEC §11.2; M3 Interfaces (step 8), score, lines 470–471, and 2026-12-02 decision.
    sample = samples["C"]
    past, present = sample.gold_provision_ids
    other = _passage(*samples["B"].gold_provision_ids)
    retrieved = (other, other, _passage(past), other, other, other, _passage(present))
    answer = Answer(sample.gold_answer, retrieved)
    scores = score(sample, answer, corpus, k_context=2).scores
    assert (scores["recall@5"], scores["recall@10"], scores["mrr"]) == (0.5, 1.0, 1 / 3)
    for result in (
        score(sample, Answer("", ()), corpus),
        score(samples["E"], answer, corpus),
    ):
        assert all(
            result.scores[key] is None for key in ("recall@5", "recall@10", "mrr")
        )


def test_score_temporal_precision_checks_each_retrieved_id_at_as_of(
    samples: dict[str, Sample], corpus: dict[str, list[Version]]
) -> None:
    # SPEC §11.2; M3 Interfaces (step 8), score, lines 485–489 in 4daadeb.
    sample = replace(samples["A"], as_of=date(2025, 1, 1))
    (current,) = sample.gold_provision_ids
    (past,) = samples["B"].gold_provision_ids
    (law,) = samples["D"].gold_provision_ids
    _, future = samples["C"].gold_provision_ids
    corpus[current].insert(
        0,
        replace(corpus[current][0], valid_from=date(2024, 1, 1), valid_to=sample.as_of),
    )
    corpus[future] = [replace(corpus[future][0], valid_from=date(2025, 1, 2))]
    missing = "168/2024/NĐ-CP#D999"
    retrieved = (
        _passage(current, law),  # both valid, including the start date
        _passage(past, current),  # past expired exactly at as_of
        _passage(current, missing),  # unknown ID in an otherwise valid passage
        _passage(future),  # known, with no version effective yet
        _passage(current),  # valid even outside k_context
    )
    assert (
        score(sample, Answer("", retrieved), corpus, k_context=4).scores[
            "temporal_precision"
        ]
        == 0.4
    )
    assert score(sample, Answer("", ()), corpus).scores["temporal_precision"] is None
    assert (
        score(samples["E"], Answer(REFUSAL, retrieved), corpus, k_context=1).scores[
            "temporal_precision"
        ]
        == 0.6
    )


def test_score_temporal_precision_rejects_superseded_enacted_text(
    samples: dict[str, Sample], corpus: dict[str, list[Version]]
) -> None:
    # review finding: 4daadeb, plan lines 285–288 and 485–489.
    sample = samples["A"]
    (provision_id,) = sample.gold_provision_ids
    enacted = corpus[provision_id][0]
    corpus[provision_id] = [
        replace(enacted, valid_to=sample.as_of),
        replace(enacted, valid_from=sample.as_of, amended_by="fixture-amendment"),
    ]
    answer = Answer(sample.gold_answer, (_passage(provision_id),))

    before_amendment = replace(sample, as_of=date(2025, 1, 1))
    assert score(before_amendment, answer, corpus).scores["temporal_precision"] == 1.0
    assert score(sample, answer, corpus).scores["temporal_precision"] == 0.0


def test_score_temporal_precision_counts_all_ten_retrieved_passages(
    samples: dict[str, Sample], corpus: dict[str, list[Version]]
) -> None:
    # review finding: 4daadeb, plan lines 285–287 and 485–486.
    sample = samples["A"]
    current = _passage(*sample.gold_provision_ids)
    expired = _passage(*samples["B"].gold_provision_ids)
    retrieved = (current,) * 5 + (expired,) * 5
    answer = Answer(sample.gold_answer, retrieved)

    assert (
        score(sample, answer, corpus, k_context=5).scores["temporal_precision"] == 0.5
    )


def test_score_result_preserves_answer_citations_ranking_and_all_score_keys(
    samples: dict[str, Sample], corpus: dict[str, list[Version]]
) -> None:
    # M3 Interfaces (step 8), Result and score, lines 459–474.
    sample = samples["C"]
    past, present = sample.gold_provision_ids
    text = "điểm g khoản 4 Điều 6 Nghị định 100/2019/NĐ-CP; điểm d khoản 7 Điều 7 Nghị định 168/2024/NĐ-CP"
    result = score(
        sample, Answer(text, (_passage(present, past), _passage(past))), corpus
    )
    assert result.sample == sample
    assert result.answer == text
    assert result.citations == (past, present)
    assert result.retrieved == ((present, past), (past,))
    assert result.scores.keys() == SCORE_KEYS


@pytest.mark.parametrize(
    ("text", "empty"), [("", True), (" \n\t", True), (REFUSAL, False)]
)
def test_score_flags_blank_answer(
    samples: dict[str, Sample], text: str, empty: bool
) -> None:
    # M3 Interfaces (step 8), Result.empty, lines 459–462 and 2026-12-02 review decision.
    assert score(samples["E"], Answer(text, ()), {}).empty is empty


def test_run_answers_each_sample_once_in_input_order(
    samples: dict[str, Sample], corpus: dict[str, list[Version]]
) -> None:
    # M3 Interfaces (step 8), temporal_precision and run, lines 485–491 in 4daadeb.
    ordered = [samples["C"], samples["B"]]
    retrieved = tuple(_passage(*samples[group].gold_provision_ids) for group in "ABD")
    calls: list[tuple[Sample, date]] = []

    class FixtureAnswerer:
        name = "B1"

        def answer(self, sample: Sample, current: date) -> Answer:
            calls.append((sample, current))
            return Answer(sample.gold_answer, retrieved)

    results = run(ordered, FixtureAnswerer(), corpus, CURRENT, k_context=1)
    assert calls == [(sample, CURRENT) for sample in ordered]
    assert [result.sample for result in results] == ordered
    assert [result.answer for result in results] == [
        sample.gold_answer for sample in ordered
    ]
    assert [result.scores["temporal_precision"] for result in results] == [2 / 3, 1 / 3]


def test_summarize_bootstraps_slices_using_only_defined_scores(
    samples: dict[str, Sample],
) -> None:
    # SPEC §§11.3–11.4; M3 Interfaces (step 8), summarize slices and n=0, lines 491–495.
    rows = [
        _result(samples["A"], "Phạt tiền.", {"fine_accuracy": 1.0}),
        _result(samples["B"], "Phạt tiền.", {"fine_accuracy": 0.0}),
        _result(samples["D"], "Phải thắt dây đai.", {"fine_accuracy": None}),
        _result(samples["E"], REFUSAL, {"fine_accuracy": None, "refusal_correct": 1.0}),
    ]
    summary = summarize(rows, seed=7)
    assert summary.keys() == {"A", "B", "C", "D", "E", "F", "colloquial", "all"}
    point, low, high = bootstrap_ci([1.0, 0.0], seed=7)
    assert summary["all"]["fine_accuracy"] == {
        "n": 2,
        "point": point,
        "low": low,
        "high": high,
    }
    assert summary["A"]["fine_accuracy"] == {
        "n": 1,
        "point": 1.0,
        "low": 1.0,
        "high": 1.0,
    }
    assert summary["B"]["fine_accuracy"] == {
        "n": 1,
        "point": 0.0,
        "low": 0.0,
        "high": 0.0,
    }
    assert summary["C"] == summary["D"] == {}
    assert (
        summary["colloquial"]
        == summary["E"]
        == {"refusal_correct": {"n": 1, "point": 1.0, "low": 1.0, "high": 1.0}}
    )


@pytest.mark.parametrize(
    ("pairs", "precision", "recall"),
    [
        (
            [
                ("E", REFUSAL),
                ("A", REFUSAL),
                ("E", "Có quy định."),
                ("E", "Có quy định."),
            ],
            0.5,
            1 / 3,
        ),
        ([("A", "Phạt tiền."), ("E", "Có quy định.")], None, 0.0),
        ([("A", REFUSAL)], 0.0, None),
    ],
)
def test_summarize_reports_split_level_refusal_precision_and_recall(
    samples: dict[str, Sample],
    pairs: list[tuple[str, str]],
    precision: float | None,
    recall: float | None,
) -> None:
    # SPEC §11.2; M3 Interfaces (step 8), summarize refusal P/R, lines 495–497.
    summary = summarize(
        [_result(samples[category], answer, {}) for category, answer in pairs]
    )
    for key, expected in (("refusal_precision", precision), ("refusal_recall", recall)):
        metric = summary["all"][key]
        # bootstrap CI only when defined (codex branch review, 2026-12-03)
        ci = set() if expected is None else {"low", "high"}
        assert metric.keys() == {"n", "point"} | ci
        assert isinstance(metric["n"], int)
        assert metric["point"] == expected
        assert all(key not in summary[group] for group in ("A", "E", "colloquial"))


def test_summarize_counts_empty_answers(samples: dict[str, Sample]) -> None:
    # M3 Interfaces (step 8), summarize empty_answers, lines 495–497.
    summary = summarize(
        [
            _result(samples["A"], "", {}, empty=True),
            _result(samples["E"], REFUSAL, {}, empty=False),
        ]
    )
    assert summary["all"]["empty_answers"] == {"n": 1}


def test_write_report_emits_four_utf8_files_and_formats_markdown_cells(
    tmp_path: Path, samples: dict[str, Sample]
) -> None:
    # SPEC §11.4; M3 Interfaces (step 8), write_report, lines 498–503.
    sample = samples["A"]
    (pid,) = sample.gold_provision_ids
    result = Result(
        sample, "Theo Điều 6.", (pid,), ((pid,),), {"fine_accuracy": 0.62}, False
    )
    refusal = _result(samples["E"], REFUSAL, {"fine_accuracy": None})
    record = {"run_id": "B1-dev-fixture", "description": "Kiểm thử"}
    summary = {
        "A": {"fine_accuracy": {"n": 20, "point": 0.62, "low": 0.48, "high": 0.75}},
        "E": {},
    }
    write_report(tmp_path, record, [result, refusal], summary)

    assert {path.name for path in tmp_path.iterdir()} == REPORT_FILES
    record_text = (tmp_path / "run.json").read_text(encoding="utf-8")
    assert "Kiểm thử" in record_text and json.loads(record_text) == record
    rows_text = (tmp_path / "results.jsonl").read_text(encoding="utf-8")
    assert "Theo Điều 6." in rows_text
    rows = [json.loads(line) for line in rows_text.splitlines()]
    assert rows == [
        {
            "id": item.sample.id,
            "category": item.sample.category,
            "style": item.sample.style,
            "answer": item.answer,
            "citations": list(item.citations),
            "retrieved": [list(ids) for ids in item.retrieved],
            "scores": item.scores,
            "empty": item.empty,
        }
        for item in (result, refusal)
    ]
    assert (
        json.loads((tmp_path / "summary.json").read_text(encoding="utf-8")) == summary
    )
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    table = [
        [cell.strip().strip("`*") for cell in line.strip().strip("|").split("|")]
        for line in report.splitlines()
        if line.lstrip().startswith("|")
    ]
    header, _, *body = table
    column = header.index("fine_accuracy")
    by_slice = {row[0]: row for row in body}
    assert by_slice["A"][column] == "0.62 [0.48, 0.75] n=20"
    assert by_slice["E"][column] == "-"


def test_write_report_leaves_no_run_json_when_results_write_fails(
    tmp_path: Path, samples: dict[str, Sample]
) -> None:
    # review finding: 4daadeb, plan lines 288–289 and 513–518.
    out_dir = tmp_path / "report"
    (out_dir / "results.jsonl").mkdir(parents=True)
    result = _result(samples["A"], samples["A"].gold_answer, {"fine_accuracy": 1.0})
    summary = summarize([result])

    with pytest.raises(OSError):
        write_report(out_dir, {"run_id": "B0-dev-fixture"}, [result], summary)

    assert not (out_dir / "run.json").exists()


@pytest.mark.parametrize("config", ["B0", "B1"])
def test_main_records_reproducible_runs_with_injected_dependencies(
    config: str, cli_reports: Path, samples: dict[str, Sample]
) -> None:
    # SPEC §11.4; M3 Interfaces (step 8), main and run record, lines 492–503 and 519–523 in 4daadeb.
    chat = FakeChat(lambda _: REFUSAL, name="fixture-chat")
    embedder = ConstantEmbedder()
    passages = [_passage(*samples["B"].gold_provision_ids)]
    assert (
        main(
            _args(config, "dev", cli_reports),
            chat=chat,
            embedder=embedder,
            passages=passages,
        )
        == 0
    )

    (out_dir,) = cli_reports.iterdir()
    assert re.fullmatch(rf"{config}-dev-\d{{8}}T\d{{6}}Z", out_dir.name)
    assert {path.name for path in out_dir.iterdir()} == REPORT_FILES
    record = json.loads((out_dir / "run.json").read_text(encoding="utf-8"))
    assert record.keys() == RECORD_KEYS
    assert record["run_id"] == out_dir.name
    assert (record["config"], record["split"]) == (config, "dev")
    assert (
        record["commit"]
        == subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    )
    assert isinstance(record["dirty"], bool)
    assert record["chat_model"] == chat.name
    assert record["embedder"] == (embedder.name if config == "B1" else None)
    assert record["prompt_version"] == "answer-v2"
    assert Path(record["dataset"]).resolve() == DATASET
    assert record["dataset_sha256"] == hashlib.sha256(DATASET.read_bytes()).hexdigest()
    assert record["corpus"] == CORPUS.as_posix()
    corpus_hash = hashlib.sha256()
    for path in sorted(CORPUS.glob("*.json"), key=lambda path: path.name):
        corpus_hash.update(path.name.encode("utf-8") + b"\0" + path.read_bytes())
    assert record["corpus_sha256"] == corpus_hash.hexdigest()
    assert record["samples"] == len(samples) == len(chat.calls)
    assert record["current"] == CURRENT.isoformat()
    assert record["bootstrap"] == {"resamples": 1000, "seed": 0}
    if config == "B1":
        assert (record["k_context"], record["k_retrieve"]) == (5, 10)
    rows = [
        json.loads(line)
        for line in (out_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    expected = [list(passages[0].provision_ids)] if config == "B1" else []
    assert [row["retrieved"] for row in rows] == [expected] * len(samples)


def test_main_records_repository_commit_from_an_external_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # review finding: 4daadeb, plan lines 288–290; SPEC §11.4.
    monkeypatch.delenv("GIT_DIR", raising=False)
    monkeypatch.delenv("GIT_WORK_TREE", raising=False)
    monkeypatch.delenv("GIT_COMMON_DIR", raising=False)
    monkeypatch.setenv("GIT_OPTIONAL_LOCKS", "0")
    expected_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    monkeypatch.chdir(tmp_path)
    git_from_tmp = subprocess.run(
        ["git", "rev-parse", "--is-inside-work-tree"], capture_output=True, check=False
    )
    assert git_from_tmp.returncode != 0
    reports = tmp_path / "reports"

    assert main(_args("B0", "dev", reports), chat=FakeChat(lambda _: REFUSAL)) == 0

    (record_path,) = reports.glob("*/run.json")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    assert record["commit"] == expected_commit


@pytest.mark.parametrize("override", [None, "2025-06-01"])
def test_main_uses_latest_as_of_across_splits_or_current_override(
    cli_reports: Path, tmp_path: Path, samples: dict[str, Sample], override: str | None
) -> None:
    # M3 Interfaces (step 8), main current, lines 479–482 and 2026-12-02 pinned date decision.
    dataset = tmp_path / "questions.jsonl"
    historical = replace(samples["B"], split="test")
    dump_samples([historical, samples["A"]], dataset)
    args = _args("B0", "test", cli_reports, dataset)
    if override is not None:
        args.extend(["--current", override])
    chat = FakeChat(lambda _: historical.gold_answer)
    assert main(args, chat=chat) == 0
    assert len(chat.calls) == 1
    expected = date.fromisoformat(override) if override else CURRENT
    assert f"Hôm nay là ngày {expected:%d/%m/%Y}." in chat.calls[0][1]["content"]
    (record_path,) = cli_reports.glob("*/run.json")
    assert (
        json.loads(record_path.read_text(encoding="utf-8"))["current"]
        == expected.isoformat()
    )


def test_main_missing_answer_deployment_exits_without_writing(
    cli_reports: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # M3 Interfaces (step 8), main config error, lines 481–486 and 2026-12-02 deployment decision.
    monkeypatch.delenv("AZURE_OPENAI_ANSWER_DEPLOYMENT", raising=False)
    assert main(_args("B0", "dev", cli_reports)) == 1
    assert "AZURE_OPENAI_ANSWER_DEPLOYMENT" in capsys.readouterr().err
    assert not cli_reports.exists()


def test_main_empty_split_exits_without_writing(
    cli_reports: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # M3 Interfaces (step 8), main empty split, lines 485–486.
    chat = FakeChat(lambda _: REFUSAL)
    assert main(_args("B0", "test", cli_reports), chat=chat) == 1
    assert capsys.readouterr().err.strip()
    assert not cli_reports.exists()
    assert chat.calls == []


def test_main_blocks_second_test_run_of_same_config_and_dataset_hash_without_writing(
    cli_reports: Path,
    tmp_path: Path,
    samples: dict[str, Sample],
    capsys: pytest.CaptureFixture[str],
) -> None:
    # SPEC §11.4; M3 Interfaces (step 8), main rerun guard, lines 485–488.
    dataset = tmp_path / "questions.jsonl"
    dump_samples([replace(samples["E"], split="test")], dataset)
    chat = FakeChat(lambda _: REFUSAL)
    assert main(_args("B0", "test", cli_reports, dataset), chat=chat) == 0
    (first_run,) = cli_reports.iterdir()
    assert {path.name for path in first_run.iterdir()} == REPORT_FILES
    # Give the stored run an earlier ID so the override can use the current timestamp.
    earlier = first_run.with_name("B0-test-20000101T000000Z")
    first_run.rename(earlier)
    record_path = earlier / "run.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["run_id"] = earlier.name
    record["created_at"] = "2000-01-01T00:00:00+00:00"
    record_path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    capsys.readouterr()

    copied = tmp_path / "duplicate.jsonl"
    copied.write_bytes(dataset.read_bytes())

    def workspace_snapshot() -> dict[Path, tuple[int, bytes | None]]:
        return {
            path.relative_to(tmp_path): (
                path.stat().st_mtime_ns,
                path.read_bytes() if path.is_file() else None,
            )
            for path in tmp_path.rglob("*")
        }

    saved = workspace_snapshot()
    args = _args("B0", "test", cli_reports, copied)
    assert main(args, chat=chat) == 1
    assert capsys.readouterr().err.strip()
    assert workspace_snapshot() == saved
    assert len(chat.calls) == 1
    assert main([*args, "--allow-test-rerun"], chat=chat) == 0
    assert len(chat.calls) == 2


def test_main_ids_answers_only_the_listed_dev_samples(
    cli_reports: Path, samples: dict[str, Sample], capsys: pytest.CaptureFixture[str]
) -> None:
    # plan m8-rule-sanction-and-backlog A2: a dev probe on a few ids.
    chat = FakeChat(lambda _: REFUSAL)
    ids = ["--ids", samples["B"].id, samples["E"].id]
    assert main([*_args("B0", "dev", cli_reports), *ids], chat=chat) == 0
    assert len(chat.calls) == 2
    assert main([*_args("B0", "test", cli_reports), *ids], chat=chat) == 1
    assert "--ids: dev only" in capsys.readouterr().err
    assert main([*_args("B0", "dev", cli_reports), "--ids", "NOPE"], chat=chat) == 1
    assert "NOPE" in capsys.readouterr().err
    assert len(chat.calls) == 2
