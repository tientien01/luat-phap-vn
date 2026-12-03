"""Regression tests for the step 1-4 review findings (plan m3-eval-baselines)."""

from pathlib import Path

import pytest

# isort: split
from eval.metrics.answer import parse_citations
from eval.metrics.numbers import parse_amounts
from eval.metrics.retrieval import mrr, recall_at_k
from eval.validate_dataset import main

M = 1_000_000


@pytest.mark.parametrize(
    ("text", "vnd"),
    [
        ("Phạt 1,000,000 đồng", {M}),  # English thousands commas
        ("800,000 đồng", {800_000}),
        ("1,000,000-2,000,000 đồng", {M, 2 * M}),
        ("0,8 triệu", {800_000}),  # Vietnamese decimal comma still works
        ("1.5 triệu", {1_500_000}),  # English decimal point before a multiplier
        ("800.000đ", {800_000}),
        ("800.000 đ", {800_000}),
        ("Điều 7 - 800.000 đồng", {800_000}),  # a citation number is not a range end
        ("từ 4 đến 6 triệu, đến 7 đồng", {4 * M, 6 * M, 7}),
    ],
)
def test_vnd_phrasings_from_review(text: str, vnd: set[int]) -> None:
    assert parse_amounts(text).vnd == vnd


def test_date_without_ngay_is_not_months() -> None:
    assert parse_amounts("từ 01 tháng 01 năm 2025").months == frozenset()


def test_malformed_amount_stays_malformed_with_multiplier() -> None:
    assert parse_amounts("12.000.0000 triệu").vnd == frozenset()


@pytest.mark.parametrize(
    ("text", "ids"),
    [
        (
            "điểm a, khoản 2, Điều 6, Nghị định 100/2019/NĐ-CP",
            ["100/2019/NĐ-CP#D6.K2.a"],
        ),
        (
            "điểm a, b khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP",
            ["100/2019/NĐ-CP#D6.K2.a", "100/2019/NĐ-CP#D6.K2.b"],
        ),
        (
            "điểm a và b khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP",
            ["100/2019/NĐ-CP#D6.K2.a", "100/2019/NĐ-CP#D6.K2.b"],
        ),
        (
            "Điều 9 Luật Trật tự, an toàn giao thông đường bộ số 36/2024/QH15",
            ["36/2024/QH15#D9"],
        ),
    ],
)
def test_citation_forms_from_review(text: str, ids: list[str]) -> None:
    assert parse_citations(text) == ids


def test_retrieval_metrics_reject_empty_gold() -> None:
    with pytest.raises(ValueError):
        recall_at_k([{"x"}], [], 5)
    with pytest.raises(ValueError):
        mrr([{"x"}], [])


def test_validate_main_missing_dataset_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    missing = tmp_path / "nope.jsonl"
    assert main([str(missing), "--current", "2026-12-02"]) == 1
    assert "nope.jsonl" in capsys.readouterr().err


def test_validate_main_empty_corpus_exits_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    data = tmp_path / "d.jsonl"
    data.write_text("", encoding="utf-8")
    empty = tmp_path / "corpus"
    empty.mkdir()
    rc = main([str(data), "--current", "2026-12-02", "--corpus", str(empty)])
    assert rc == 1
    assert "corpus" in capsys.readouterr().err
