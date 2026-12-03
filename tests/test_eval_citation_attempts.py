"""Acceptance tests for citation precision in M4 step 2."""

import pytest
from deepeval.test_case import LLMTestCase

# isort: split
from eval.metrics import answer

GOLD_CITATION = "168/2024/NĐ-CP#D5"


@pytest.mark.parametrize(
    "text,expected",
    [
        pytest.param(
            "theo điểm đ khoản 3 Điều 7 Nghị định 168, bị phạt",
            1,
            id="incomplete-decree",
        ),
        pytest.param(
            "(áp dụng theo điểm k khoản 3 Điều 168/2024/NĐ-CP)",
            1,
            id="number-as-article",
        ),
        pytest.param("khoản 2 Điều 6 Nghị định này", 1, id="unnumbered-decree"),
        pytest.param("Điều 6", 1, id="bare-article"),
        pytest.param(
            "khoản 1 Điều 3 và khoản 1 Điều 47 Luật 36/2024/QH15", 0, id="shared-number"
        ),
        pytest.param("Điều 5 Nghị định 168/2024/NĐ-CP", 0, id="parsed-citation"),
        pytest.param(
            "Điều 7 Nghị định 168. Mức phạt theo Luật 36/2024/QH15", 1, id="sentence"
        ),
        pytest.param("theo quy định hiện hành", 0, id="no-article"),
        pytest.param("ĐIỀU 6a; Điều 7", 2, id="case-and-letter-suffix"),
        pytest.param("Điều 6; Luật 36/2024/QH15", 1, id="semicolon"),
        pytest.param("Điều 6 Nghị định 168\nLuật 36/2024/QH15", 1, id="newline"),
        pytest.param(
            "Điều 7 quy định phạt 200.000 đồng theo Nghị định 168/2024/NĐ-CP",
            0,
            id="thousands-separator",
        ),
        pytest.param("Luật 36/2024/QH15 có Điều 6", 1, id="number-before-article"),
    ],
)
def test_citation_attempts(text: str, expected: int) -> None:
    # SPEC §11.2; M4 plan step 2; task card criterion 1 and segment contract.
    assert answer.citation_attempts(text) == expected


@pytest.mark.parametrize(
    "pred,unparsed,expected",
    [
        pytest.param([GOLD_CITATION], {"unparsed": 1}, 0.5, id="mixed"),
        pytest.param([], {"unparsed": 2}, 0.0, id="unparsed-only"),
        pytest.param([], {"unparsed": 0}, None, id="no-attempts"),
        pytest.param([GOLD_CITATION, "168/2024/NĐ-CP#D7"], {}, 0.5, id="legacy-mixed"),
        pytest.param([], {}, None, id="legacy-empty"),
    ],
)
def test_citation_precision_with_unparsed(
    pred: list[str], unparsed: dict[str, int], expected: float | None
) -> None:
    # SPEC §11.2; M4 plan step 2; task card criterion 2.
    assert answer.citation_precision(pred, {GOLD_CITATION}, **unparsed) == expected


@pytest.mark.parametrize(
    "output,score,skipped",
    [
        pytest.param("Điều 7 Nghị định 168", 0.0, False, id="unparsed-only"),
        pytest.param(
            "Điều 5 Nghị định 168/2024/NĐ-CP. Xem thêm Điều 7 Nghị định 168",
            0.5,
            False,
            id="mixed",
        ),
        pytest.param("Theo quy định hiện hành.", 0.0, True, id="no-article"),
    ],
)
def test_citation_precision_metric_scores_actual_output(
    output: str, score: float, skipped: bool
) -> None:
    # SPEC §11.2; M4 plan step 2; task card criterion 3 and metric contract.
    metric = answer.CitationPrecisionMetric()
    metric.measure(
        LLMTestCase(
            input="Vượt đèn đỏ bị phạt bao nhiêu?",
            actual_output=output,
            expected_output="Áp dụng Điều 5 Nghị định 168/2024/NĐ-CP.",
            metadata={"gold_provision_ids": [GOLD_CITATION]},
        )
    )
    assert metric.skipped is skipped
    if not skipped:
        assert metric.score == score


@pytest.mark.parametrize("punctuation", ["!", "?"], ids=["exclamation", "question"])
def test_citation_attempts_end_segment_at_exclamation_or_question(
    punctuation: str,
) -> None:
    # M4 step 2 review task card, criterion 1 (SPEC §11.2).
    text = f"Điều 7 Nghị định 168{punctuation} Luật 36/2024/QH15 quy định khác."
    assert answer.citation_attempts(text) == 1
