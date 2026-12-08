"""Plan m8-rule-sanction-and-backlog A2: a past single-day question tells the
model its day, so a rule expired today still answers it."""

from datetime import date
from typing import cast

import pytest

from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Pipeline
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Dense

CURRENT = date(2026, 12, 2)
LINE = "Thời điểm áp dụng:"


class Search:
    def search(self, query: str, k: int, allowed: object = None) -> list[int]:
        return [0]


@pytest.mark.parametrize(
    ("question", "as_of", "expected"),
    [
        ("Ngày 25/10/2018 xe máy vượt đèn đỏ bị phạt bao nhiêu?", None, "25/10/2018"),
        ("Xe máy vượt đèn đỏ bị phạt bao nhiêu?", None, None),  # today
        ("Năm 2018 xe máy vượt đèn đỏ bị phạt bao nhiêu?", None, None),  # a span
        ("Xe máy vượt đèn đỏ bị phạt bao nhiêu?", date(2018, 10, 25), None),  # picker
        ("Ngày 25 tháng 10 năm 2018 vượt đèn đỏ phạt bao nhiêu?", None, "25/10/2018"),
        ("Ngày 02/12/2026 xe máy vượt đèn đỏ bị phạt bao nhiêu?", None, None),  # today
        ("Từ 25/10/2018 đến nay vượt đèn đỏ phạt thế nào?", None, None),  # a span
    ],
)
def test_past_single_day_adds_the_applied_date(
    question: str, as_of: date | None, expected: str | None
) -> None:
    chunk = Chunk("0", "Quy định", "100/2019/NĐ-CP", ("x",), date(2000, 1, 1), None)
    chat = FakeChat(lambda _: REFUSAL)
    pipeline = Pipeline(
        chat=chat, chunks=[chunk], dense=cast(Dense, Search()), temporal=True
    )

    pipeline.answer(question, CURRENT, as_of=as_of)

    user = chat.calls[0][-1]["content"]
    if expected is None:
        assert LINE not in user
    else:
        assert f"{LINE} {expected}" in user
