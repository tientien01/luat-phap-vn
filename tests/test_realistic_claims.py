"""Acceptance tests: claims other than money, months and points need a source.

Authority: agent §17.3 (mandatory verification reuses generation/verify.py)
and US-01 AC4 (what is shown equals the cited source). A source is a context
passage, a record's behavior_text or other_penalties, or the question.
"""

from datetime import date

import pytest

from luatgt.generation import Passage
from luatgt.generation.verify import Check, verify
from luatgt.ingest.extract import Violation

DECREE = "168/2024/NĐ-CP"
POINT_ID = f"{DECREE}#D7.K7.c"
CITATION = f"điểm c khoản 7 Điều 7 Nghị định {DECREE}"
BASE = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông."


def passage(text: str = "") -> Passage:
    return Passage(text=f"{BASE} {text}", document_id=DECREE, provision_ids=(POINT_ID,))


def record(
    behavior: str = BASE,
    other: tuple[str, ...] = (),
    months: int | None = None,
    points: int | None = None,
) -> Violation:
    return Violation(
        provision_id=POINT_ID,
        document_id=DECREE,
        vehicle_type="motorbike",
        behavior_text=behavior,
        fine_min=None,
        fine_max=None,
        suspension_min_months=months,
        suspension_max_months=months,
        points_deducted=points,
        other_penalties=other,
        source_ids=(POINT_ID,),
        valid_from=date(2025, 1, 1),
        valid_to=None,
    )


def answer(claim: str) -> str:
    return f"{claim} (theo {CITATION})."


def assert_unsourced(check: Check) -> None:
    assert check.ok is False
    assert any("không có trong nguồn" in p for p in check.problems), check.problems


def assert_ok(check: Check) -> None:
    assert check.ok is True, check.problems


@pytest.mark.parametrize(
    "claim",
    [
        "Chạy 80 km/h là vi phạm",
        "Nồng độ cồn 50 miligam/100 mililít máu",
        "Nồng độ cồn 50mg/100ml máu",
        "Nồng độ cồn 0,25 miligam/1 lít khí thở",
        "Xe bị tạm giữ 7 ngày",
        "Người lái bị phạt tù",
        "Người lái sẽ đi tù",
        "Người lái bị tước giấy phép lái xe",
        "Người lái bị tước bằng lái",
        "Người lái bị trừ điểm",
    ],
)
def test_claim_without_a_source_is_rejected(claim: str) -> None:
    # Source: agent §17.3 verification, US-01 AC4.
    check = verify(answer(claim), [passage()], {POINT_ID}, [record()])

    assert_unsourced(check)


@pytest.mark.parametrize(
    ("claim", "source"),
    [
        ("Chạy 80 km/h là vi phạm", "Tốc độ 60 km/h."),
        ("Quá tốc độ từ 10 đến 20 km/h", "Quá tốc độ trên 20 km/h."),
        ("Quá tốc độ từ 10 đến 20 km/h", "Quá tốc độ từ 10 km/h."),
        ("Nồng độ cồn 50mg/100ml máu", "Quá 80 miligam/100 mililít máu."),
        ("Nồng độ cồn 0,4 miligam/1 lít", "Quá 0,25 miligam/1 lít khí thở."),
        ("Xe bị tạm giữ 7 ngày", "Tạm giữ phương tiện 10 ngày."),
    ],
)
def test_claim_that_differs_from_the_source_is_rejected(
    claim: str, source: str
) -> None:
    # Source: agent §17.3 verification, US-01 AC4; both ends of a range count.
    assert_unsourced(verify(answer(claim), [passage(source)], {POINT_ID}))


@pytest.mark.parametrize(
    ("claim", "source"),
    [
        ("Chạy 80 km/h là vi phạm", "Tốc độ 80 km/h."),
        ("Quá tốc độ từ 10 đến 20 km/h", "Quá từ 10 km/h đến 20 km/h."),
        (
            "Nồng độ cồn 50mg/100ml máu",
            "Chưa vượt quá 50 miligam/100 mililít máu.",
        ),
        (
            "Nồng độ cồn 50 miligam/100 mililít máu",
            "Chưa vượt quá 50mg/100ml máu.",
        ),
        ("Nồng độ cồn 0,25mg/1 lít", "Quá 0,25 miligam/1 lít khí thở."),
        ("Xe bị tạm giữ 7 ngày", "Tạm giữ phương tiện 07 ngày."),
        ("Xe bị tạm giữ 07 ngày", "Tạm giữ phương tiện 7 ngày."),
        ("Người lái bị phạt tù", "Có thể bị phạt tù."),
        ("Người lái sẽ đi tù", "Có thể bị phạt tù."),
        (
            "Người lái bị tước bằng lái",
            "Bị tước quyền sử dụng giấy phép lái xe.",
        ),
        ("Người lái bị trừ điểm", "Bị trừ điểm giấy phép lái xe."),
    ],
)
def test_claim_with_a_context_source_passes(claim: str, source: str) -> None:
    # Source: agent §17.3 verification, US-01 AC4.
    assert_ok(verify(answer(claim), [passage(source)], {POINT_ID}))


@pytest.mark.parametrize(
    ("claim", "source"),
    [
        ("Chạy 80 km/h là vi phạm", record(behavior="Chạy 80 km/h")),
        ("Xe bị tạm giữ 7 ngày", record(other=("tạm giữ xe 07 ngày",))),
        ("Người lái bị phạt tù", record(other=("phạt tù",))),
        ("Người lái bị tước giấy phép lái xe", record(months=2)),
        ("Người lái bị trừ điểm", record(points=4)),
    ],
)
def test_claim_with_a_record_source_passes(claim: str, source: Violation) -> None:
    # Source: agent §17.3 (violation records), US-01 AC4.
    assert_ok(verify(answer(claim), [passage()], {POINT_ID}, [source]))


@pytest.mark.parametrize(
    ("claim", "question"),
    [
        ("Với tốc độ 80 km/h bạn đã vi phạm", "Chạy 80 km/h có sao không?"),
        ("Mức 0,25mg/1 lít là vi phạm", "Thổi 0,25 miligam/1 lít thì sao?"),
        ("Sau 7 ngày bạn vẫn vi phạm", "Quá hạn 07 ngày thì sao?"),
    ],
)
def test_quantity_the_user_gave_passes(claim: str, question: str) -> None:
    # Source: agent §17.3; a quantity the user states about themselves.
    assert_ok(verify(answer(claim), [passage()], {POINT_ID}, question=question))


@pytest.mark.parametrize(
    "claim",
    [
        "Người lái không bị tước giấy phép lái xe",
        "Người lái không bị trừ điểm",
        "Quy định áp dụng từ ngày 01/01/2025",
    ],
)
def test_negated_penalty_and_date_are_no_claims(claim: str) -> None:
    # Source: agent §17.3 verification; existing results do not change.
    assert_ok(verify(answer(claim), [passage()], {POINT_ID}, [record()]))


@pytest.mark.parametrize(
    ("claim", "question"),
    [
        ("Người lái bị phạt tù", "Uống rượu lái xe có bị phạt tù không?"),
        ("Người lái bị tước bằng lái", "Vượt đèn đỏ có bị tước bằng lái không?"),
        ("Người lái bị trừ điểm", "Vượt đèn đỏ có bị trừ điểm không?"),
    ],
)
def test_asking_about_a_penalty_is_no_source_for_it(claim: str, question: str) -> None:
    check = verify(answer(claim), [passage()], {POINT_ID}, question=question)
    assert not check.ok
    assert any("không có trong nguồn" in p for p in check.problems)
