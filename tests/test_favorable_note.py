"""Plan m8-rule-sanction-and-backlog A9: when the law applied to a past day is
heavier than today's, the answer ends with a more-favorable-law note
(temporal-model §4.4; user-stories US-02 AC3). Deterministic, no LLM call."""

from dataclasses import replace
from datetime import date
from typing import cast

import pytest

from luatgt.generation.citations import REFUSAL
from luatgt.generation.favorable import NOTE, lighter_today
from luatgt.generation.generate import Pipeline
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Dense

TODAY = date(2026, 12, 2)
BEHAVIOR = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
PAST = Violation(
    "100/2019/NĐ-CP#D6.K2.a", "100/2019/NĐ-CP", "car", BEHAVIOR, 3_000_000, 5_000_000,
    None, None, None, (), ("100/2019/NĐ-CP#D6.K2.a",), date(2020, 1, 1), date(2025, 1, 1),
)  # fmt: skip
NOW = replace(
    PAST, provision_id="168/2024/NĐ-CP#D6.K2.a", fine_max=4_000_000, valid_from=date(2025, 1, 1),
    valid_to=None,
)  # fmt: skip


def _today(fine_max: int | None, **changes: object) -> Violation:
    return replace(NOW, fine_max=fine_max, **changes)  # type: ignore[arg-type]


# temporal-model §4.4; US-02 AC3
@pytest.mark.parametrize(
    ("cited", "records", "expected"),
    [
        (PAST, [PAST, _today(2_000_000)], True),  # lighter today
        (PAST, [PAST, _today(5_000_000)], False),  # same
        (PAST, [PAST, _today(6_000_000)], False),  # heavier
        (PAST, [PAST, _today(2_000_000, fine_min=3_500_000)], False),  # min higher
        (PAST, [PAST, _today(2_000_000, suspension_max_months=3)], False),  # longer
        (PAST, [PAST, _today(2_000_000, vehicle_type="motorcycle")], False),
        (  # unrelated behavior
            PAST,
            [PAST, _today(2_000_000, behavior_text="Dừng xe trên cầu")],
            False,
        ),
        (PAST, [PAST], False),  # no record valid today
        (replace(PAST, fine_max=None), [PAST, _today(2_000_000)], False),
        (NOW, [NOW], False),  # the cited record is valid today
    ],
    ids=[
        "lighter", "same", "heavier", "min-higher", "longer-suspension", "other-vehicle", "unrelated-behavior",
        "none-today", "fine-none", "cited-is-current",
    ],
)  # fmt: skip
def test_lighter_today(
    cited: Violation, records: list[Violation], expected: bool
) -> None:
    assert lighter_today([cited], records, TODAY) is expected


class Search:
    def search(self, query: str, k: int, allowed: object = None) -> list[int]:
        return [0]


CITE = "Theo điểm a khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP, phạt 5.000.000 đồng."
PAST_DAY = "Ngày 25/10/2024 ô tô vượt đèn đỏ bị phạt bao nhiêu?"


def chunk() -> Chunk:
    return Chunk(
        "0", "Quy định", "100/2019/NĐ-CP", (PAST.provision_id,), date(2000, 1, 1), None
    )


def _answer(question: str, today_max: int, reply: str = CITE) -> str:
    pipeline = Pipeline(
        chat=FakeChat(lambda _: reply),
        chunks=[chunk()],
        dense=cast(Dense, Search()),
        temporal=True,
        records=[PAST, _today(today_max)],
    )
    return pipeline.answer(question, TODAY).text


# US-02 AC3
def test_past_day_lighter_today_ends_with_note() -> None:
    text = _answer(PAST_DAY, 2_000_000)
    assert NOTE and text.endswith(NOTE)


# US-02 AC3
def test_past_day_heavier_today_has_no_note() -> None:
    assert NOTE not in _answer(PAST_DAY, 6_000_000)


# US-02 AC3
def test_undated_question_has_no_note() -> None:
    q = "Ô tô vượt đèn đỏ bị phạt bao nhiêu?"
    assert NOTE not in _answer(q, 2_000_000)


# Lead A9 review: the note attaches only to a behavior the answer cites
def test_uncited_answer_has_no_note() -> None:
    text = _answer(PAST_DAY, 2_000_000, "Mức phạt là 5.000.000 đồng.")
    assert NOTE not in text


# Lead A9 review: a refusal stays exactly the refusal
def test_refusal_has_no_note() -> None:
    assert _answer(PAST_DAY, 2_000_000, REFUSAL) == REFUSAL
