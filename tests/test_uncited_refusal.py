"""An answer that says it found no rule but cites none is a refusal, whatever
else it claims (realistic question R30): US-01 wants each claim sourced, and
US-05 AC3 shows no citation with a refusal."""

from datetime import date

import pytest

from luatgt.api.answers import MESSAGES, is_refusal, respond
from luatgt.api.main import trace_details
from luatgt.generation.generate import Generated
from luatgt.generation.verify import says_refusal

R30 = (
    "Các quy định về trừ điểm đối với hành vi lấn làn theo Nghị định "
    "168/2024/NĐ-CP đã hết hiệu lực từ ngày 15/08/2026.\n\n"
    "KHÔNG TÌM THẤY QUY ĐỊNH"
)
PARTIAL = (
    "1. Không nhường đường: phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng "
    "(điểm c khoản 6 Điều 7 Nghị định 168/2024/NĐ-CP).\n"
    "2. Xe không có đèn tín hiệu: KHÔNG TÌM THẤY QUY ĐỊNH."
)
RAW_ID = "Phạt [168/2024/NĐ-CP#D7.K7.c]. Lỗi thứ hai: không tìm thấy quy định."


def gen(text: str) -> Generated:
    return Generated(text, (), ())


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("KHÔNG TÌM THẤY QUY ĐỊNH", True),
        ("  Không tìm thấy quy định.", True),
        (R30, True),
        (PARTIAL, False),
        (RAW_ID, False),
        ("Phạt theo khoản 1 Điều 7 Nghị định 168/2024/NĐ-CP.", False),
        ("Không cần giấy phép.", False),
    ],
)
def test_says_refusal(text: str, expected: bool) -> None:
    assert says_refusal(text) is expected
    assert is_refusal(gen(text)) is expected


def test_the_uncited_claim_does_not_reach_the_user() -> None:
    out = respond(gen(R30), date(2026, 12, 28), "t")
    assert out.answer == MESSAGES[None]
    assert out.citations == []


def test_a_partial_answer_is_kept_whole() -> None:
    assert respond(gen(PARTIAL), date(2026, 12, 28), "t").answer == PARTIAL


def test_the_trace_is_tagged_as_a_model_refusal() -> None:
    assert "refusal:model" in trace_details(gen(R30), 0.0)["tags"]
