"""Answer metric tests: citations, Fine Accuracy, refusal, DeepEval wrappers."""

import asyncio

import pytest
from deepeval.test_case import LLMTestCase

# isort: split
from eval.metrics.answer import (
    REFUSAL,
    CitationPrecisionMetric,
    CitationRecallMetric,
    FineAccuracyMetric,
    citation_matches,
    citation_precision,
    citation_recall,
    fine_correct,
    is_refusal,
    parse_citations,
    refusal_pr,
)

D100 = "100/2019/NĐ-CP"
D168 = "168/2024/NĐ-CP"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("điểm a khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP", [f"{D100}#D6.K2.a"]),
        ("khoản 4 Điều 7 Nghị định số 168/2024/NĐ-CP", [f"{D168}#D7.K4"]),
        ("Điều 9 Luật 36/2024/QH15", ["36/2024/QH15#D9"]),
        ("Điểm a Khoản 2 điều 6 Nghị định 100/2019/NĐ-CP", [f"{D100}#D6.K2.a"]),
        ("khoản 4 Điều 7 của Nghị định 168/2024/NĐ-CP", [f"{D168}#D7.K4"]),
        ("khoản 4 Điều 7 của Nghị định số 168/2024/NĐ-CP", [f"{D168}#D7.K4"]),
        ("Điều 6 Nghị định 100/2019/ND-CP", [f"{D100}#D6"]),
    ],
)
def test_parse_citations_forms(text: str, expected: list[str]) -> None:
    assert parse_citations(text) == expected


def test_parse_citations_keeps_order_of_several() -> None:
    text = (
        "Theo khoản 4 Điều 7 Nghị định 168/2024/NĐ-CP và "
        "điểm a khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP, người vi phạm bị phạt."
    )
    assert parse_citations(text) == [f"{D168}#D7.K4", f"{D100}#D6.K2.a"]


@pytest.mark.parametrize(
    "text", ["khoản 2 Điều 6 Nghị định này", "Điều 6", "theo quy định hiện hành"]
)
def test_parse_citations_skips_citation_without_document_number(text: str) -> None:
    assert parse_citations(text) == []


@pytest.mark.parametrize(
    "pred,gold,expected",
    [
        (f"{D100}#D6.K2", f"{D100}#D6.K2", True),
        (f"{D100}#D6.K2.a", f"{D100}#D6.K2", True),
        (f"{D100}#D6.K2.a", f"{D100}#D6", True),
        (f"{D100}#D6", f"{D100}#D6.K2", False),
        (f"{D100}#D61", f"{D100}#D6", False),
        (f"{D168}#D6.K2", f"{D100}#D6.K2", False),
    ],
)
def test_citation_matches_equal_or_descendant(
    pred: str, gold: str, expected: bool
) -> None:
    assert citation_matches(pred, gold) is expected


def test_citation_precision_share_of_predictions_matching_gold() -> None:
    pred = [f"{D100}#D6.K2.a", f"{D100}#D7"]
    assert citation_precision(pred, {f"{D100}#D6.K2"}) == 0.5


def test_citation_precision_none_when_no_predictions() -> None:
    assert citation_precision([], {f"{D100}#D6"}) is None


def test_citation_recall_share_of_gold_found() -> None:
    gold = {f"{D100}#D6.K2", f"{D168}#D7.K4"}
    assert citation_recall([f"{D100}#D6.K2.a"], gold) == 0.5


def test_citation_recall_none_when_no_gold() -> None:
    assert citation_recall([f"{D100}#D6"], set()) is None


GOLD = "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng"


def test_fine_correct_same_amounts() -> None:
    assert fine_correct("Bạn bị phạt từ 4 đến 6 triệu đồng.", GOLD) is True


def test_fine_correct_missing_end_is_wrong() -> None:
    assert fine_correct("Phạt tiền 4.000.000 đồng.", GOLD) is False


def test_fine_correct_extra_amount_is_wrong() -> None:
    answer = "Phạt từ 4.000.000 đồng đến 6.000.000 đồng, hoặc 8.000.000 đồng."
    assert fine_correct(answer, GOLD) is False


def test_fine_correct_ignores_kinds_absent_from_gold() -> None:
    answer = GOLD + ", tước giấy phép lái xe từ 01 tháng đến 03 tháng"
    assert fine_correct(answer, GOLD) is True


def test_fine_correct_checks_every_kind_in_gold() -> None:
    gold = GOLD + " và trừ điểm giấy phép lái xe 04 điểm"
    assert fine_correct(GOLD, gold) is False
    assert fine_correct(gold, gold) is True


def test_fine_correct_none_when_gold_has_no_numbers() -> None:
    assert fine_correct("Phạt 800.000 đồng", "Không bị xử phạt") is None


def test_refusal_constant() -> None:
    assert REFUSAL == "KHÔNG TÌM THẤY QUY ĐỊNH"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("KHÔNG TÌM THẤY QUY ĐỊNH", True),
        ("Xin lỗi, không tìm thấy quy định phù hợp.", True),
        ("Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng", False),
    ],
)
def test_is_refusal_case_insensitive_contains(text: str, expected: bool) -> None:
    assert is_refusal(text) is expected


def test_refusal_pr_precision_and_recall() -> None:
    pairs = [(True, True), (True, False), (False, True), (False, False)]
    assert refusal_pr(pairs) == (0.5, 0.5)
    assert refusal_pr([(True, True), (False, True)]) == (1.0, 0.5)


def test_refusal_pr_none_when_undefined() -> None:
    assert refusal_pr([(False, True)]) == (None, 0.0)
    assert refusal_pr([(True, False)]) == (0.0, None)
    assert refusal_pr([]) == (None, None)


def _case(
    actual: str, expected: str = GOLD, gold_ids: list[str] | None = None
) -> LLMTestCase:
    return LLMTestCase(
        input="Vượt đèn đỏ bị phạt bao nhiêu?",
        actual_output=actual,
        expected_output=expected,
        metadata={"gold_provision_ids": gold_ids or []},
    )


def test_fine_accuracy_metric_pass() -> None:
    m = FineAccuracyMetric()
    m.measure(_case("Phạt từ 4 đến 6 triệu đồng"))
    assert m.threshold == 1.0
    assert (m.score, m.success, m.skipped) == (1.0, True, False)


def test_fine_accuracy_metric_fail() -> None:
    m = FineAccuracyMetric()
    m.measure(_case("Phạt 800.000 đồng"))
    assert (m.score, m.success) == (0.0, False)


def test_fine_accuracy_metric_skipped_without_gold_numbers() -> None:
    m = FineAccuracyMetric()
    m.measure(_case("Phạt 800.000 đồng", expected="Không bị xử phạt"))
    assert m.skipped is True


def test_fine_accuracy_metric_async_matches_sync() -> None:
    m = FineAccuracyMetric()
    asyncio.run(m.a_measure(_case("Phạt từ 4 đến 6 triệu đồng")))
    assert (m.score, m.success) == (1.0, True)


ANSWER = (
    "Theo điểm a khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP và "
    "Điều 7 Nghị định 168/2024/NĐ-CP."
)


def test_citation_precision_metric_score() -> None:
    m = CitationPrecisionMetric()
    m.measure(_case(ANSWER, gold_ids=[f"{D100}#D6.K2"]))
    assert m.threshold == 1.0
    assert (m.score, m.success) == (0.5, False)


def test_citation_precision_metric_skipped_without_citations() -> None:
    m = CitationPrecisionMetric()
    m.measure(_case("Phạt tiền.", gold_ids=[f"{D100}#D6.K2"]))
    assert m.skipped is True


def test_citation_recall_metric_score() -> None:
    m = CitationRecallMetric()
    asyncio.run(m.a_measure(_case(ANSWER, gold_ids=[f"{D100}#D6.K2", f"{D168}#D7"])))
    assert m.threshold == 1.0
    assert (m.score, m.success) == (1.0, True)


def test_citation_recall_metric_skipped_without_gold() -> None:
    m = CitationRecallMetric()
    m.measure(_case(ANSWER, gold_ids=[]))
    assert m.skipped is True
