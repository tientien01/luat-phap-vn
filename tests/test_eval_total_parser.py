"""Step 6 total parser: the group F total read from the answer text.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 6 detail" (Interface, Total from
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


# --- total sentence (rule v2) ----------------------------------------------------

# Real dev answers that rule v1 ("last 'tổng' window") misread.
F016 = (
    "Nếu bạn vi phạm cả ba hành vi trong cùng một lần, tổng mức phạt tiền sẽ từ "
    "32.000.000 đồng đến 38.000.000 đồng. Cụ thể: phạt từ 18.000.000 đồng đến "
    "20.000.000 đồng cho hành vi điều khiển xe không gắn biển số (điểm c khoản 9 "
    "Điều 6 Nghị định 168/2024/NĐ-CP); phạt từ 4.000.000 đồng đến 6.000.000 đồng "
    "cho hành vi thứ hai; phạt từ 10.000.000 đồng đến 12.000.000 đồng cho hành vi "
    "thứ ba (điểm b khoản 7 Điều 13 Nghị định 168/2024/NĐ-CP). Điểm phạt là 6 điểm "
    "do vi phạm điều khiển xe không gắn biển số là vi phạm có điểm cao nhất trong "
    "các vi phạm này."
)
F018 = (
    "Nếu vi phạm cả ba hành vi, tổng mức phạt tiền sẽ từ 3.400.000 đồng đến "
    "4.800.000 đồng. Ngoài ra, bạn sẽ bị trừ 4 điểm trên giấy phép lái xe (theo "
    "điểm k khoản 3, điểm a khoản 6 và điểm d khoản 4 Điều 7 Nghị định "
    "168/2024/NĐ-CP)."
)
F032 = (
    "Nếu vi phạm cả hai hành vi, bạn sẽ bị phạt tiền từ 2.100.000 đồng đến "
    "3.200.000 đồng. Cụ thể, phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng và bị "
    "tước giấy phép lái xe từ 3 đến 5 tháng theo điểm b khoản 6 Điều 6 Nghị định "
    "100/2019/NĐ-CP; đồng thời phạt thêm từ 100.000 đồng đến 200.000 đồng theo "
    "điểm c khoản 1 Điều 17 Nghị định 100/2019/NĐ-CP."
)
F038 = (
    "Nếu xe ô tô của bạn vừa vượt đèn đỏ, vừa chạy quá tốc độ quy định trên 35 km/h "
    "vào ngày 23/12/2026, bạn sẽ bị phạt tiền từ 20.000.000 đồng đến 26.000.000 "
    "đồng và bị trừ 6 điểm trên giấy phép lái xe. Mức phạt này được quy định tại "
    "điểm e khoản 8 Điều 21 và điểm a khoản 7 Điều 6 Nghị định 168/2024/NĐ-CP."
)
D1226 = date(2026, 12, 23)


def test_f016_total_before_per_violation_rows_and_points_sentence() -> None:
    # Interface v2: largest amount (38M) picks the sentence; points from the later
    # sentence without a VND amount.
    assert parse_total(F016, D1226) == total(32_000_000, 38_000_000, 6)


def test_f018_points_in_next_sentence() -> None:
    # Interface v2: last points amount of a sentence with no VND amount.
    assert parse_total(F018, date(2025, 8, 2)) == total(3_400_000, 4_800_000, 4)


def test_f032_total_sentence_without_tong() -> None:
    # Interface v2: "tổng" is not needed; no points before 2025 -> None.
    assert parse_total(F032, date(2024, 10, 17)) == total(2_100_000, 3_200_000, None)


def test_f038_one_sentence_total_and_points() -> None:
    # Interface v2: first points amount of the total sentence.
    assert parse_total(F038, D1226) == total(20_000_000, 26_000_000, 6)


def test_smoke_answer_with_points() -> None:
    # Interface v2: largest amount 10M; min right before it; points in sentence.
    assert parse_total(SMOKE_POINTS, AFTER) == total(6_000_000, 10_000_000, 2)


def test_smoke_answer_without_points_after_2025() -> None:
    # Interface v2: per-violation amounts/points after the total are not the
    # total's; absent points on/after 2025-01-01 -> 0.
    assert parse_total(SMOKE_NO_POINTS, AFTER) == total(12_600_000, 17_000_000, 0)


def test_per_violation_points_with_vnd_are_not_total_points() -> None:
    # Interface v2: only a sentence with no VND amount supplies fallback points.
    text = (
        "Hành vi 1 phạt từ 1.000.000 đồng đến 2.000.000 đồng và trừ 4 điểm. "
        "Tổng mức phạt từ 3.000.000 đồng đến 5.000.000 đồng."
    )
    assert parse_total(text, AFTER) == total(3_000_000, 5_000_000, 0)
    assert parse_total(text, BEFORE) == total(3_000_000, 5_000_000, None)


def test_tong_word_is_irrelevant() -> None:
    # Interface v2: the total sentence is found by the largest amount alone.
    want = total(1_000_000, 2_000_000, 0)
    for word in ["tổng", "Tổng cộng", "TỔNG", "Cả hai hành vi", ""]:
        text = f"{word} phạt từ 1.000.000 đồng đến 2.000.000 đồng."
        assert parse_total(text, AFTER) == want


def test_text_without_total_parses_largest_row() -> None:
    # Interface v2: no total sentence -> the sentence with the largest amount.
    text = (
        "Phạt từ 4.000.000 đồng đến 6.000.000 đồng, trừ 2 điểm. "
        "Phạt từ 2.000.000 đồng đến 4.000.000 đồng."
    )
    assert parse_total(text, AFTER) == total(4_000_000, 6_000_000, 2)
    assert score_total(sample(), text) == 0.0  # gold is 6M-10M


def test_first_sentence_holding_the_largest_amount_wins() -> None:
    # Interface v2: "first sentence holding the largest VND amount".
    text = "Phạt 5.000.000 đồng, trừ 2 điểm. Tổng 5.000.000 đồng, trừ 4 điểm."
    assert parse_total(text, AFTER) == total(5_000_000, 5_000_000, 2)


def test_thousands_dots_do_not_end_the_sentence() -> None:
    # Interface v2: a "." between two digits does not split sentences.
    got = parse_total("Tổng phạt 4.000.000 đồng.", AFTER)
    assert got is not None and got["fine_min"] == 4_000_000


def test_newline_splits_sentences() -> None:
    # Interface v2: every newline ends a sentence.
    got = parse_total("Tổng mức phạt:\n- 1.000.000 đồng đến 2.000.000 đồng", AFTER)
    assert got == total(1_000_000, 2_000_000, 0)
    got = parse_total("Tổng mức phạt 1.000.000 đồng\n2.000.000 đồng, trừ 3 điểm", AFTER)
    assert got == total(2_000_000, 2_000_000, 3)


def test_text_without_closing_period() -> None:
    # Interface v2: the last sentence needs no closing ".".
    got = parse_total("Tổng mức phạt từ 1.000.000 đồng đến 2.000.000 đồng", AFTER)
    assert got == total(1_000_000, 2_000_000, 0)


def test_nfd_input_is_normalized() -> None:
    # Interface v2: "Text is NFC-normalized".
    nfd = unicodedata.normalize("NFD", SMOKE_POINTS)
    assert nfd != SMOKE_POINTS
    assert parse_total(nfd, AFTER) == total(6_000_000, 10_000_000, 2)


# --- min / max -------------------------------------------------------------------


def test_single_amount_sets_min_equal_max() -> None:
    # Interface v2: fine_min = fine_max when no amount precedes the largest.
    got = parse_total("Tổng mức phạt là 2.000.000 đồng.", AFTER)
    assert got == total(2_000_000, 2_000_000, 0)


def test_largest_first_gives_min_equal_max() -> None:
    # Interface v2: min is the amount right BEFORE the largest, never after it.
    text = "Tổng mức phạt tối đa 10.000.000 đồng, tối thiểu 6.000.000 đồng."
    assert parse_total(text, AFTER) == total(10_000_000, 10_000_000, 0)


def test_min_is_the_amount_right_before_the_largest() -> None:
    # Interface v2: "the VND amount right before it in that sentence".
    text = "Tổng phạt 1.000.000 đồng, hoặc 3.000.000 đồng đến 9.000.000 đồng."
    assert parse_total(text, AFTER) == total(3_000_000, 9_000_000, 0)


def test_amounts_in_other_units() -> None:
    # Interface v2: amounts come from parse_amounts ("0,8 triệu", "800 nghìn").
    got = parse_total("Tổng mức phạt từ 800 nghìn đồng đến 1,5 triệu đồng.", AFTER)
    assert got == total(800_000, 1_500_000, 0)


# --- points ----------------------------------------------------------------------


def test_points_first_points_amount_in_total_sentence() -> None:
    # Interface v2: "the first points amount of the total sentence".
    text = "Tổng mức phạt 1.000.000 đồng, trừ 4 điểm, sau đó trừ 6 điểm."
    assert parse_total(text, BEFORE) == total(1_000_000, 1_000_000, 4)


def test_points_last_of_sentences_without_vnd() -> None:
    # Interface v2: "the last points amount of a sentence with no VND amount".
    text = "Tổng mức phạt 1.000.000 đồng. Trừ 2 điểm. Cuối cùng bị trừ 4 điểm."
    assert parse_total(text, BEFORE) == total(1_000_000, 1_000_000, 4)


def test_total_sentence_points_beat_later_sentence() -> None:
    # Interface v2: total-sentence points come before the fallback.
    text = "Tổng mức phạt 1.000.000 đồng, trừ 2 điểm. Trừ 6 điểm."
    assert parse_total(text, AFTER) == total(1_000_000, 1_000_000, 2)


@pytest.mark.parametrize("phrase", ["không bị trừ điểm", "không trừ điểm"])
@pytest.mark.parametrize("as_of", [BEFORE, AFTER])
def test_no_points_phrase_gives_zero(phrase: str, as_of: date) -> None:
    # Interface v2: the phrase gives 0 whatever the date.
    text = f"Tổng mức phạt 1.000.000 đồng và {phrase}."
    assert parse_total(text, as_of) == total(1_000_000, 1_000_000, 0)


def test_no_points_phrase_in_another_sentence_case_insensitive() -> None:
    # Interface v2: the phrase is looked for in the text, case-insensitively.
    text = "Tổng mức phạt 1.000.000 đồng. Bạn Không Bị Trừ Điểm."
    assert parse_total(text, BEFORE) == total(1_000_000, 1_000_000, 0)


def test_absent_points_zero_on_2025_01_01() -> None:
    # Interface v2: `as_of >= 2025-01-01` -> 0, boundary included.
    got = parse_total("Tổng mức phạt 1.000.000 đồng.", NEW_YEAR)
    assert got == total(1_000_000, 1_000_000, 0)


def test_absent_points_none_before_2025() -> None:
    # Interface v2: None before 2025-01-01 (2017 question, no points sentence).
    text = "Tổng mức phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng."
    assert parse_total(text, date(2024, 12, 31)) == total(3_000_000, 5_000_000, None)
    assert parse_total(text, date(2017, 5, 1)) == total(3_000_000, 5_000_000, None)


@pytest.mark.parametrize("as_of", [BEFORE, AFTER])
def test_citation_letter_is_not_points(as_of: date) -> None:
    # Interface v2 via parse_amounts: "điểm a" is a citation, not points.
    text = "Tổng mức phạt 1.000.000 đồng theo điểm a khoản 5 Điều 6 Nghị định 168/2024."
    want = 0 if as_of >= NEW_YEAR else None
    assert parse_total(text, as_of) == total(1_000_000, 1_000_000, want)


# --- None cases ------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "",
        "Tổng hợp lại, hai hành vi đều bị xử phạt.",
        "Mức phạt do cơ quan có thẩm quyền quyết định, trừ 2 điểm.",
    ],
)
def test_none_without_any_vnd_amount(text: str) -> None:
    # Interface v2: "no VND amount anywhere -> None"; empty text -> None.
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
