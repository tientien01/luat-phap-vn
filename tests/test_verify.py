"""Acceptance tests for M5 step 5 citation and amount verification."""

import re
from copy import deepcopy
from datetime import date

from luatgt.generation import Passage
from luatgt.generation.citations import REFUSAL
from luatgt.ingest.extract import Violation

# isort: split
from luatgt.generation.verify import Check, retry_messages, verify

DECREE = "168/2024/NĐ-CP"
POINT_ID = f"{DECREE}#D7.K7.c"
CLAUSE_ID = f"{DECREE}#D7.K7"
POINT_CITATION = f"điểm c khoản 7 Điều 7 Nghị định {DECREE}"
CLAUSE_CITATION = f"khoản 7 Điều 7 Nghị định {DECREE}"
BEHAVIOR = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
POINT_PASSAGE = Passage(
    text=f"Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng ... c) {BEHAVIOR};",
    document_id=DECREE,
    provision_ids=(POINT_ID,),
)


def test_accepts_corpus_citations_and_amounts_in_context() -> None:
    # SPEC §7.2 step 6; M5 plan step 5; task card criterion 5.
    answer = f"Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng theo {POINT_CITATION}."

    assert verify(answer, [POINT_PASSAGE], {POINT_ID}).ok


def test_rejects_and_names_citation_missing_from_corpus() -> None:
    # SPEC §7.2 step 6 and US-06 AC2; M5 plan step 5; task card criterion 6.
    answer = f"Áp dụng {POINT_CITATION}."

    check = verify(answer, [POINT_PASSAGE], {CLAUSE_ID})

    assert not check.ok
    assert any(POINT_ID in problem for problem in check.problems), check.problems


def test_requires_context_citation_match_at_provision_boundary() -> None:
    # SPEC §7.2 step 6 and US-06 AC2; M5 plan step 5; task card criterion 7.
    corpus_ids = {CLAUSE_ID, POINT_ID}
    point_answer = f"Áp dụng {POINT_CITATION}."
    clause_answer = f"Áp dụng {CLAUSE_CITATION}."
    clause = Passage(POINT_PASSAGE.text, DECREE, (CLAUSE_ID,))
    different_clause_id = f"{DECREE}#D7.K70"
    different_clause = Passage("Quy định khác.", DECREE, (different_clause_id,))

    assert not verify(point_answer, [], corpus_ids).ok
    assert not verify(
        clause_answer, [different_clause], corpus_ids | {different_clause_id}
    ).ok
    assert verify(point_answer, [clause], corpus_ids).ok
    assert verify(clause_answer, [POINT_PASSAGE], corpus_ids).ok


def test_rejects_unparseable_citation_attempt() -> None:
    # SPEC §11.2 and US-06 AC2; M5 plan step 5; task card criterion 8.
    answer = f"Áp dụng {POINT_CITATION}. Xem thêm Điều 7 Nghị định 168."

    assert not verify(answer, [POINT_PASSAGE], {POINT_ID}).ok


def test_rejects_unsupported_amounts_and_accepts_equivalent_notation() -> None:
    # SPEC §7.2 step 6; M5 plan step 5; task card criterion 9.
    fine_amount = r"\b(?:5[., ]?000[., ]?000|5\s+(?:triệu|million))\b"
    for claim, amount in (
        ("Phạt tiền 5.000.000 đồng", fine_amount),
        ("Phạt tiền 5 triệu", fine_amount),
        ("Tước giấy phép lái xe 3 tháng", r"\b0*3\b"),
        ("Trừ 2 điểm giấy phép lái xe", r"\b0*2\b"),
    ):
        check = verify(f"{claim} theo {POINT_CITATION}.", [POINT_PASSAGE], {POINT_ID})
        assert not check.ok, claim
        assert any(
            re.search(amount, problem, re.IGNORECASE) for problem in check.problems
        ), (
            claim,
            check.problems,
        )

    answer = f"Phạt tiền 4 triệu đồng theo {POINT_CITATION}."
    assert verify(answer, [POINT_PASSAGE], {POINT_ID}).ok


def test_accepts_amounts_supplied_only_by_violation_record() -> None:
    # SPEC §7.2 step 6; M5 plan step 5; task card criterion 10.
    # Deliberately omit all amounts from the passage to isolate record support.
    context = [Passage(f"c) {BEHAVIOR};", DECREE, (POINT_ID,))]
    record = Violation(
        provision_id=POINT_ID,
        document_id=DECREE,
        vehicle_type="motorbike",
        behavior_text=BEHAVIOR,
        fine_min=4_000_000,
        fine_max=6_000_000,
        suspension_min_months=2,
        suspension_max_months=4,
        points_deducted=3,
        other_penalties=(),
        source_ids=(POINT_ID,),
        valid_from=date(2025, 1, 1),
        valid_to=None,
    )
    answer = (
        "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng, "
        "tước giấy phép lái xe từ 2 tháng đến 4 tháng, "
        f"trừ 3 điểm theo {POINT_CITATION}."
    )

    assert verify(answer, context, {POINT_ID}, records=[record]).ok


def test_accepts_refusal_without_citations() -> None:
    # SPEC §7.3 and US-05 AC1–AC3; M5 plan step 5; task card criterion 11.
    assert verify(REFUSAL, [], set()).ok


def test_retry_appends_answer_and_all_problems_without_mutating_prompt() -> None:
    # SPEC §7.2 step 6 and US-06 AC2; M5 plan step 5; task card criterion 12.
    prompt = [
        {"role": "system", "content": "Chỉ trả lời dựa trên quy định được cung cấp."},
        {"role": "user", "content": "Xe máy vượt đèn đỏ bị phạt bao nhiêu?"},
    ]
    original_prompt = deepcopy(prompt)
    answer = "Phạt 5.000.000 đồng theo Điều 7 Nghị định 168."
    check = Check(
        False, ("Thiếu số hiệu nghị định", "Không có căn cứ cho 5.000.000 đồng")
    )

    retry = retry_messages(prompt, answer, check)

    assert prompt == original_prompt
    assert retry[:-2] == original_prompt
    assert retry[-2] == {"role": "assistant", "content": answer}
    assert retry[-1]["role"] == "user"
    for problem in check.problems:
        assert problem in retry[-1]["content"]
