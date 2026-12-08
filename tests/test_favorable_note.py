"""Plan m8-rule-sanction-and-backlog A9: when the law applied to a past day is
heavier than today's, the answer ends with a more-favorable-law note
(temporal-model §4.4; user-stories US-02 AC3). Deterministic, no LLM call."""

from dataclasses import replace
from datetime import date
from typing import cast

import pytest
from luatgt.generation.favorable import NOTE, lighter_today

from luatgt.generation.generate import Pipeline
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeChat
from luatgt.retrieval.hybrid import Dense

TODAY = date(2026, 12, 2)
BEHAVIOR = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
PAST = Violation(
    "p1", "100/2019/NĐ-CP", "car", BEHAVIOR, 3_000_000, 5_000_000,
    None, None, None, (), ("p1",), date(2020, 1, 1), date(2025, 1, 1),
)  # fmt: skip
NOW = replace(
    PAST, provision_id="n1", fine_max=4_000_000, valid_from=date(2025, 1, 1),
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
        "lighter", "same", "heavier", "other-vehicle", "unrelated-behavior",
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


def _answer(question: str, today_max: int) -> str:
    chunk = Chunk("0", "Quy định", "100/2019/NĐ-CP", ("p1",), date(2000, 1, 1), None)
    pipeline = Pipeline(
        chat=FakeChat(lambda _: "Mức phạt là 5.000.000 đồng."),
        chunks=[chunk],
        dense=cast(Dense, Search()),
        temporal=True,
        records=[PAST, _today(today_max)],
    )
    return pipeline.answer(question, TODAY).text


# US-02 AC3
def test_past_day_lighter_today_ends_with_note() -> None:
    text = _answer("Ngày 25/10/2024 ô tô vượt đèn đỏ bị phạt bao nhiêu?", 2_000_000)
    assert NOTE and text.endswith(NOTE)


# US-02 AC3
def test_past_day_heavier_today_has_no_note() -> None:
    text = _answer("Ngày 25/10/2024 ô tô vượt đèn đỏ bị phạt bao nhiêu?", 6_000_000)
    assert NOTE not in text


# US-02 AC3
def test_undated_question_has_no_note() -> None:
    assert NOTE not in _answer("Ô tô vượt đèn đỏ bị phạt bao nhiêu?", 2_000_000)
