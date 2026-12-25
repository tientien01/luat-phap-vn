"""The answer text states the total points (plan m9a Q11 A, SPEC §17.3): code
adds the sentence from `compute_total_fine` when the model left it out."""

from datetime import date
from typing import Any

import pytest
from agent_support import (
    C_LIGHT,
    C_SPEED,
    CAR_LIGHT,
    CAR_SPEED,
    LIGHT_ID,
    LIGHT_PID,
    LOOK_LIGHT,
    LOOK_OLD,
    LOOK_SPEED,
    OLD_ID,
    OLD_PID,
    SPEED_ID,
    SPEED_PID,
    TEXT_LIGHT,
    TEXT_TOTAL,
    TEXT_TWO_PERIODS,
    Rig,
    fin,
    fin_light,
    look,
    make_ctx,
    run_script,
    violation,
)

from eval.metrics.agent import parse_total
from luatgt.agent.loop import AgentResult

ADDED = (
    "Tổng điểm giấy phép lái xe bị trừ: 4 điểm "
    "(chỉ trừ theo vi phạm có mức trừ điểm cao nhất)."
)
FINES = (
    f"Tổng mức phạt từ 2.800.000 đồng đến 4.000.000 đồng theo {C_LIGHT} và {C_SPEED}."
)
PER_ITEM = (
    f"{FINES}\n- Vượt đèn đỏ: 800.000 đồng đến 1.000.000 đồng, trừ 4 điểm.\n"
    "- Quá tốc độ: 2.000.000 đồng đến 3.000.000 đồng."
)


def two(text: str, rig: Rig | None = None) -> AgentResult:
    script = [
        look(LOOK_LIGHT),
        look(LOOK_SPEED),
        fin(text, [LIGHT_ID, SPEED_ID], [LIGHT_PID, SPEED_PID]),
    ]
    result = (rig or Rig()).start(script).run()
    assert result.status == "answer"
    return result


@pytest.mark.parametrize(
    "text",
    [
        FINES,
        PER_ITEM,  # one violation's points are not said to be the total
        FINES.replace("Tổng mức phạt", "Xe quá tổng trọng lượng, trừ 4 điểm, phạt"),
    ],
    ids=["none", "per-item", "gross-weight"],
)
def test_missing_total_points_are_added(text: str) -> None:
    result = two(text)
    assert result.summary == f"{text}\n\n{ADDED}"
    assert result.total is not None and result.total["points"] == 4


def test_added_sentence_is_read_as_the_total() -> None:
    assert parse_total(two(PER_ITEM).text, date(2025, 6, 1)) == {
        "fine_min": 2_800_000,
        "fine_max": 4_000_000,
        "points": 4,
    }


def test_stated_total_points_are_not_repeated() -> None:
    assert two(TEXT_TOTAL).summary == TEXT_TOTAL


def test_stated_total_with_other_points_gets_the_computed_one() -> None:
    text = FINES.replace(" theo", ", trừ 2 điểm, theo")  # 2: the other record's
    assert two(text).summary == f"{text}\n\n{ADDED}"


def test_points_of_each_violation_beside_the_total_are_not_the_total() -> None:
    text = FINES.replace(" theo", " (đèn đỏ trừ 4 điểm, quá tốc độ trừ 2 điểm) theo")
    assert two(text).summary == f"{text}\n\n{ADDED}"


@pytest.mark.parametrize(
    "text",
    [
        (
            f"Vượt đèn đỏ theo {C_LIGHT} và quá tốc độ theo {C_SPEED}. Không tìm thấy "
            "quy định về lỗi không mang giấy tờ nên chưa thể tính tổng."
        ),
        (
            "Nếu vượt đèn đỏ thì phạt từ 800.000 đồng đến 1.000.000 đồng, trừ 4 điểm "
            f"theo {C_LIGHT}; hoặc nếu quá tốc độ thì phạt từ 2.000.000 đồng đến "
            f"3.000.000 đồng, trừ 2 điểm theo {C_SPEED}."
        ),
    ],
    ids=["violation-without-match", "alternatives"],
)
def test_no_total_points_without_a_total_fine(text: str) -> None:
    assert two(text).summary == text  # US-10 AC3: no partial total


def test_one_violation_and_two_periods_have_no_total_sentence() -> None:
    assert run_script([look(), fin_light()])[1].text == TEXT_LIGHT
    periods = fin(TEXT_TWO_PERIODS, [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID])
    result = run_script([look(LOOK_OLD), look(), periods])[1]
    assert result.status == "answer"
    assert result.summary == TEXT_TWO_PERIODS


@pytest.mark.parametrize(
    "change",
    [{"points_deducted": None}, {"suspension_max_months": 3}],
    ids=["no-points", "suspension"],
)
def test_no_sentence_when_no_points_are_deducted(change: dict[str, Any]) -> None:
    def rebuilt(r: Any) -> Any:
        fields = {f: getattr(r, f) for f in r.__dataclass_fields__} | change
        return violation(fields.pop("provision_id"), **fields)

    records = (rebuilt(CAR_LIGHT), rebuilt(CAR_SPEED))
    result = two(FINES, Rig(make_ctx(records=records)))
    assert result.total is not None and result.total["points"] == 0
    assert result.summary == FINES
