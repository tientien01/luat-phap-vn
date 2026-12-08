"""Regression tests for the codex branch review (plan m3-eval-baselines)."""

import hashlib
import json
import subprocess
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

# isort: split
from eval import draft, rescore, run_eval
from eval.baselines import Answer
from eval.metrics.answer import parse_citations, periods_correct, stated_dates
from eval.metrics.ci import bootstrap_ci
from eval.metrics.numbers import parse_amounts
from eval.report import summarize
from eval.schema import Sample, dump_samples, load_samples
from luatgt.llm import FakeChat

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures" / "eval"
GOLD_C = (
    "Từ 2022-01-01 đến hết 2024-12-31: Phạt tiền từ 800.000 đồng đến "
    "1.000.000 đồng. Từ 2025-01-01 đến 2026-12-02: Phạt tiền từ 4.000.000 "
    "đồng đến 6.000.000 đồng."
)
WRONG_DATE = "Đến 31/12/2023: 800.000 - 1 triệu đồng. Từ 01/01/2024: 4 - 6 triệu."


def _samples() -> dict[str, Sample]:
    return {s.category: s for s in load_samples(FIXTURES / "questions.jsonl")}


def test_range_start_already_in_dong_takes_no_multiplier() -> None:
    assert parse_amounts("800.000 đến 1 triệu đồng").vnd == {800_000, 1_000_000}
    assert parse_amounts("4 đến 6 triệu").vnd == {4_000_000, 6_000_000}


def test_citation_keeps_inserted_clause_and_article_letters() -> None:
    assert parse_citations("khoản 7a Điều 23 Nghị định 100/2019/NĐ-CP") == [
        "100/2019/NĐ-CP#D23.K7a"
    ]
    assert parse_citations("Điều 5a Luật 36/2024/QH15") == ["36/2024/QH15#D5a"]


def test_stated_dates_forms() -> None:
    text = "Từ 01/7/2024, ngày 1 tháng 1 năm 2025, 2025-01-02, 31/02/2024, 4.000.000"
    assert stated_dates(text) == {date(2024, 7, 1), date(2025, 1, 1), date(2025, 1, 2)}


@pytest.mark.parametrize(
    ("answer", "ok"),
    [
        ("Đến 31/12/2024: 800.000 - 1 triệu đồng. Từ 01/01/2025: 4 đến 6 triệu.", True),
        # a recap after the periods repeats amounts: still in order
        (
            (
                "Trước 01/01/2025 phạt 800.000 đến 1.000.000 đồng; từ 01/01/2025 "
                "phạt 4.000.000 đến 6.000.000 đồng. Như vậy tăng từ 800.000–"
                "1.000.000 đồng lên 4.000.000–6.000.000 đồng."
            ),
            True,
        ),
        (WRONG_DATE, False),  # right amounts, wrong change date (codex finding)
        # plan M7 #9 (a): reverse period order (today first) is now accepted
        ("Từ 01/01/2025: 4 đến 6 triệu. Trước đó: 800.000 - 1 triệu đồng.", True),
        ("Phạt 800.000 đến 1 triệu đồng, nay 4 đến 6 triệu đồng.", False),  # no date
    ],
)
def test_periods_correct(answer: str, ok: bool) -> None:
    assert periods_correct(answer, GOLD_C) is ok


def test_periods_correct_none_for_single_period_gold() -> None:
    assert periods_correct("Phạt 4 triệu", "Phạt tiền từ 4.000.000 đồng") is None


def test_score_uses_period_scorer_for_group_c() -> None:
    c = replace(_samples()["C"], gold_answer=GOLD_C)
    result = run_eval.score(c, Answer(WRONG_DATE, ()), corpus={})
    assert result.scores["fine_accuracy"] == 0.0


def test_bootstrap_ignores_undefined_resamples() -> None:
    def stat(xs: list[int]) -> float:
        return float("nan") if 0 in xs else 1.0

    _, low, high = bootstrap_ci([1, 1, 1, 0], stat)
    assert (low, high) == (1.0, 1.0)


def test_refusal_pr_gets_bootstrap_ci() -> None:
    s = _samples()
    results = [
        run_eval.Result(s["E"], "KHÔNG TÌM THẤY QUY ĐỊNH", (), (), {}, False),
        run_eval.Result(s["A"], "Phạt 4 triệu", (), (), {}, False),
    ]
    cell = summarize(results)["all"]["refusal_precision"]
    assert cell["point"] == 1.0 and {"low", "high"} <= cell.keys()


def test_main_refuses_existing_report_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Frozen(run_eval.datetime):
        @classmethod
        def now(cls, tz: object = None) -> "Frozen":
            return cls(2000, 1, 1, tzinfo=run_eval.UTC)

    monkeypatch.setattr(run_eval, "datetime", Frozen)
    reports = tmp_path / "reports"
    (reports / "B0-dev-20000101T000000Z").mkdir(parents=True)
    chat = FakeChat(lambda _: "x")
    argv = ["--config", "B0", "--split", "dev", "--reports", str(reports)]
    argv += ["--dataset", str(FIXTURES / "questions.jsonl")]
    argv += ["--corpus", str(FIXTURES / "consolidated")]
    assert run_eval.main(argv, chat=chat) == 1
    assert chat.calls == []


def test_draft_refuses_to_overwrite_review(tmp_path: Path) -> None:
    review = tmp_path / "review.md"
    review.write_text("human edits", encoding="utf-8")
    chat = FakeChat(lambda _: "x")
    assert draft.main(["--current", "2026-12-02", "--out", str(tmp_path)], chat) == 1
    assert review.read_text(encoding="utf-8") == "human edits"
    assert chat.calls == []


def test_rescore_updates_answer_scores_and_records_scorer_commit(
    tmp_path: Path,
) -> None:
    dataset = tmp_path / "q.jsonl"
    c = replace(_samples()["C"], gold_answer=GOLD_C)
    dump_samples([c], dataset)
    run_dir = tmp_path / "B0-dev-x"
    run_dir.mkdir()
    sha = hashlib.sha256(dataset.read_bytes()).hexdigest()
    record = {"run_id": "B0-dev-x", "commit": "old", "dataset_sha256": sha}
    (run_dir / "run.json").write_text(json.dumps(record), encoding="utf-8")
    row = {
        "id": c.id,
        "category": "C",
        "style": c.style,
        "answer": WRONG_DATE,
        "citations": [],
        "retrieved": [["a#D1"]],
        "scores": {"fine_accuracy": 1.0, "recall@10": 0.5},
        "empty": False,
    }
    (run_dir / "results.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")

    assert rescore.main([str(run_dir), "--dataset", str(dataset)]) == 0

    record = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True)
    assert record["commit"] == "old"
    assert record["rescored"]["commit"] == head.strip()
    lines = (run_dir / "results.jsonl").read_text(encoding="utf-8").splitlines()
    (new,) = [json.loads(line) for line in lines]
    assert new["scores"]["fine_accuracy"] == 0.0
    assert new["scores"]["recall@10"] == 0.5  # retrieval scores kept
    assert new["retrieved"] == [["a#D1"]]


def test_rescore_refuses_other_dataset(tmp_path: Path) -> None:
    run_dir = tmp_path / "r"
    run_dir.mkdir()
    (run_dir / "run.json").write_text('{"dataset_sha256": "x"}', encoding="utf-8")
    argv = [str(run_dir), "--dataset", str(FIXTURES / "questions.jsonl")]
    assert rescore.main(argv) == 1
