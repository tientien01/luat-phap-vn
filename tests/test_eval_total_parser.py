"""Step 6 total parser: the group F total read from the answer text.

Source: docs/plans/active/m9a-agent-mcp.md "Step 6 detail" (Interface, Total from
text, Q7 A), docs/product/evaluation.md 11.6 row "Total fine accuracy". Pure
functions: no LLM, no network. Sentences follow real smoke-run agent answers.
"""

import unicodedata
from datetime import date

import pytest

from eval import report
from eval.baselines import Answer
from eval.gold_total import GoldRow, GoldTotal, compute_total, gold_answer
from eval.metrics.agent import parse_total, score_total
from eval.run_eval import score
from eval.schema import Sample

AFTER = date(2025, 1, 28)
BEFORE = date(2024, 6, 1)
NEW_YEAR = date(2025, 1, 1)

# Smoke-run answer: per-violation sentences, then a total with points.
SMOKE_POINTS = (
    "Người điều khiển ô tô vượt đèn đỏ bị phạt tiền từ 4.000.000 đồng đến "
    "6.000.000 đồng và bị trừ 2 điểm theo điểm a khoản 5 Điều 6 Nghị định "
    "168/2024/NĐ-CP. Đồng thời, nếu không có giấy phép lái xe thì bị phạt từ "
    "2.000.000 đồng đến 4.000.000 đồng theo điểm a khoản 2 Điều 17 Nghị định "
    "168/2024/NĐ-CP. Tổng mức phạt tiền cho hai hành vi này là từ 6.000.000 đồng "
    "đến 10.000.000 đồng, bị trừ 2 điểm (theo quy định điểm trừ của hành vi có "
    "điểm cao nhất)."
)
# Smoke-run answer where a violation suspends the licence: no points.
SMOKE_NO_POINTS = (
    "Nếu vi phạm cả hai hành vi, thì tổng mức phạt tiền sẽ từ 12.600.000 đồng "
    "đến 17.000.000 đồng. Trong đó, mức phạt cho hành vi thứ nhất là từ "
    "4.000.000 đồng đến 6.000.000 đồng."
)


def total(min_: int, max_: int, points: int | None) -> dict[str, int | None]:
    return {"fine_min": min_, "fine_max": max_, "points": points}


# --- window rule -----------------------------------------------------------------


def test_smoke_answer_with_points() -> None:
    # Interface: window, min/max, points.
    assert parse_total(SMOKE_POINTS, AFTER) == total(6_000_000, 10_000_000, 2)


def test_smoke_answer_without_points_after_2025() -> None:
    # Interface: absent points on/after 2025-01-01 -> 0. Window ends at the first
    # "." after "đồng", so the later per-violation amounts are ignored.
    assert parse_total(SMOKE_NO_POINTS, AFTER) == total(12_600_000, 17_000_000, 0)


def test_earlier_per_violation_amounts_are_ignored() -> None:
    # Interface: only the "tổng" window counts.
    text = (
        "Hành vi 1 bị phạt từ 1.000.000 đồng đến 2.000.000 đồng. "
        "Tổng mức phạt từ 6.000.000 đồng đến 10.000.000 đồng."
    )
    assert parse_total(text, AFTER) == total(6_000_000, 10_000_000, 0)


def test_thousands_dots_do_not_end_the_window() -> None:
    # Interface: a "." between two digits does not end the window.
    got = parse_total("Tổng phạt 4.000.000 đồng.", AFTER)
    assert got is not None and got["fine_min"] == 4_000_000


def test_last_window_with_an_amount_wins() -> None:
    # Interface: "The last window holding at least one VND amount".
    text = (
        "Tổng mức phạt từ 1.000.000 đồng đến 2.000.000 đồng. "
        "Tổng cộng cả hai hành vi từ 3.000.000 đồng đến 5.000.000 đồng."
    )
    assert parse_total(text, AFTER) == total(3_000_000, 5_000_000, 0)


def test_later_total_window_without_amount_is_skipped() -> None:
    # Interface: a window with no VND amount does not count; the earlier one does.
    text = "Tổng mức phạt từ 3.000.000 đồng đến 5.000.000 đồng. Tổng quan thì rõ."
    assert parse_total(text, AFTER) == total(3_000_000, 5_000_000, 0)


def test_newline_ends_the_window() -> None:
    # Interface: window ends at the first newline.
    assert (
        parse_total("Tổng mức phạt:\n- 1.000.000 đồng đến 2.000.000 đồng", AFTER)
        is None
    )
    got = parse_total("Tổng mức phạt 1.000.000 đồng\n2.000.000 đồng", AFTER)
    assert got == total(1_000_000, 1_000_000, 0)


def test_window_without_closing_period_runs_to_end_of_text() -> None:
    # Interface: "else at the end of the text".
    got = parse_total("Tổng mức phạt từ 1.000.000 đồng đến 2.000.000 đồng", AFTER)
    assert got == total(1_000_000, 2_000_000, 0)


@pytest.mark.parametrize("word", ["tổng", "Tổng", "TỔNG", "Tổng cộng", "tổng cộng"])
def test_total_word_is_case_insensitive(word: str) -> None:
    # Interface: "Each case-insensitive 'tổng' opens a window".
    got = parse_total(f"{word} phạt từ 1.000.000 đồng đến 2.000.000 đồng.", AFTER)
    assert got == total(1_000_000, 2_000_000, 0)


def test_nfd_input_is_normalized() -> None:
    # Interface: "Text is NFC-normalized".
    nfd = unicodedata.normalize("NFD", SMOKE_POINTS)
    assert nfd != SMOKE_POINTS
    assert parse_total(nfd, AFTER) == total(6_000_000, 10_000_000, 2)


# --- min / max -------------------------------------------------------------------


def test_single_amount_sets_min_equal_max() -> None:
    # Interface: "fine_min when there is one".
    got = parse_total("Tổng mức phạt là 2.000.000 đồng.", AFTER)
    assert got == total(2_000_000, 2_000_000, 0)


def test_amounts_in_other_units() -> None:
    # Interface: amounts come from parse_amounts ("0,8 triệu", "800 nghìn").
    got = parse_total("Tổng mức phạt từ 800 nghìn đồng đến 1,5 triệu đồng.", AFTER)
    assert got == total(800_000, 1_500_000, 0)


# --- points ----------------------------------------------------------------------


def test_points_first_points_amount_in_window() -> None:
    # Interface: "its first points amount".
    text = "Tổng mức phạt 1.000.000 đồng, trừ 4 điểm, sau đó trừ 6 điểm."
    assert parse_total(text, BEFORE) == total(1_000_000, 1_000_000, 4)


@pytest.mark.parametrize("phrase", ["không bị trừ điểm", "không trừ điểm"])
@pytest.mark.parametrize("as_of", [BEFORE, AFTER])
def test_no_points_phrase_gives_zero(phrase: str, as_of: date) -> None:
    # Interface: the phrase gives 0 whatever the date.
    text = f"Tổng mức phạt 1.000.000 đồng và {phrase}."
    assert parse_total(text, as_of) == total(1_000_000, 1_000_000, 0)


def test_absent_points_zero_on_2025_01_01() -> None:
    # Interface: `as_of >= 2025-01-01` -> 0, boundary included.
    got = parse_total("Tổng mức phạt 1.000.000 đồng.", NEW_YEAR)
    assert got == total(1_000_000, 1_000_000, 0)


def test_absent_points_none_before_2025() -> None:
    # Interface: None before 2025-01-01 (2017 question, no points sentence).
    text = "Tổng mức phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng."
    assert parse_total(text, date(2024, 12, 31)) == total(3_000_000, 5_000_000, None)
    assert parse_total(text, date(2017, 5, 1)) == total(3_000_000, 5_000_000, None)


@pytest.mark.parametrize("as_of", [BEFORE, AFTER])
def test_citation_letter_is_not_points(as_of: date) -> None:
    # Interface via parse_amounts: "điểm a" is a citation, not points.
    text = "Tổng mức phạt 1.000.000 đồng theo điểm a khoản 5 Điều 6 Nghị định 168/2024."
    want = 0 if as_of >= NEW_YEAR else None
    assert parse_total(text, as_of) == total(1_000_000, 1_000_000, want)


# --- None cases ------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Phạt từ 4.000.000 đồng đến 6.000.000 đồng và trừ 2 điểm.",  # no "tổng"
        "Tổng hợp lại, hai hành vi đều bị xử phạt. Mức phạt từ 1.000.000 đồng.",
        "Tổng mức phạt do cơ quan có thẩm quyền quyết định, trừ 2 điểm.",
    ],
)
def test_none_without_total_amount(text: str) -> None:
    # Interface: "none -> None"; empty text -> None.
    assert parse_total(text, AFTER) is None


# --- score_total -----------------------------------------------------------------

ROWS = (
    GoldRow("d#1", 4_000_000, 6_000_000, 2, None, None),
    GoldRow("d#2", 2_000_000, 4_000_000, 2, None, None),
)
GOLD = compute_total(ROWS, AFTER)  # 6.000.000 - 10.000.000, 2 points


def sample(category: str = "F", as_of: date = AFTER) -> Sample:
    is_f = category == "F"
    return Sample(
        id=f"{category.lower()}-test",
        question="Vượt đèn đỏ và không có giấy phép lái xe bị phạt bao nhiêu?",
        as_of=as_of,
        gold_provision_ids=("d#1", "d#2"),
        gold_answer=gold_answer(ROWS, GOLD) if is_f else "Phạt 4.000.000 đồng.",
        category=category,
        vehicle_type="car",
        split="dev",
        style="formal",
        gold_rows=ROWS if is_f else None,
        gold_total=GOLD if is_f else None,
    )


def test_score_total_none_outside_group_f() -> None:
    # Interface: None unless sample.category == "F".
    assert score_total(sample("A"), SMOKE_POINTS) is None


def test_score_total_one_for_correct_text() -> None:
    # Interface: total_correct(parse_total(text, as_of), gold_total).
    assert GOLD == GoldTotal(6_000_000, 10_000_000, 2)
    assert score_total(sample(), SMOKE_POINTS) == 1.0
    assert score_total(sample(), gold_answer(ROWS, GOLD)) == 1.0


def test_score_total_zero_for_wrong_total() -> None:
    wrong = SMOKE_POINTS.replace("10.000.000", "9.000.000")
    assert score_total(sample(), wrong) == 0.0
    assert score_total(sample(), SMOKE_NO_POINTS) == 0.0


def test_score_total_zero_when_total_sentence_omitted() -> None:
    # Interface: no total sentence -> parse_total None -> 0.0.
    per_violation_only = gold_answer(ROWS, GOLD).rsplit("Tổng", 1)[0]
    assert score_total(sample(), per_violation_only) == 0.0
    assert score_total(sample(), "") == 0.0


def test_score_total_old_date_gold_points_none() -> None:
    # Interface: before 2025 gold points is None and the text has no points.
    rows = (GoldRow("d#1", 1_000_000, 2_000_000, 2, None, None),)
    s = Sample(
        "f-old", "q", date(2017, 5, 1), ("d#1",), "x", "F", "car", "dev", "formal",
        rows, compute_total(rows, date(2017, 5, 1)),
    )  # fmt: skip
    text = "Tổng mức phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng."
    assert score_total(s, text) == 1.0


# --- run_eval.score and report.METRICS -------------------------------------------


def test_run_score_adds_total_fine_accuracy_for_f() -> None:
    # Interface: scores["total_fine_accuracy"] = score_total(sample, answer.text).
    f_scores = score(sample(), Answer(SMOKE_POINTS, ()), {}).scores
    assert f_scores["total_fine_accuracy"] == 1.0
    wrong = score(sample(), Answer(SMOKE_NO_POINTS, ()), {}).scores
    assert wrong["total_fine_accuracy"] == 0.0


def test_run_score_total_fine_accuracy_none_outside_f() -> None:
    a_scores = score(sample("A"), Answer("Phạt 4.000.000 đồng.", ()), {}).scores
    assert "total_fine_accuracy" in a_scores
    assert a_scores["total_fine_accuracy"] is None


def test_run_score_earlier_keys_unchanged() -> None:
    # Interface: "earlier metrics and their values unchanged".
    old = {
        "fine_accuracy", "citation_precision", "citation_recall",
        "refusal_correct", "recall@5", "recall@10", "mrr", "temporal_precision",
    }  # fmt: skip
    scores = score(sample("A"), Answer("Phạt 4.000.000 đồng.", ()), {}).scores
    assert set(scores) == old | {"total_fine_accuracy"}
    assert scores["fine_accuracy"] == 1.0


def test_report_metrics_lists_total_fine_accuracy() -> None:
    assert "total_fine_accuracy" in report.METRICS
