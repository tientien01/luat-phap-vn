"""The prose the UI shows and the full text the evaluation reads (SPEC §9,
§10, US-10 AC2/AC3; plan m9a step 7b)."""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from agent_support import (
    C_LIGHT,
    C_SPEED,
    CURRENT,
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
    Rig,
    fin,
    look,
    make_ctx,
)

from eval.metrics.agent import parse_total
from luatgt.agent.loop import AgentResult
from luatgt.api.agent import AgentResponse, agent_response
from luatgt.generation.numbers import parse_amounts

PROSE = (
    "Bạn bị phạt tổng cộng từ 2.800.000 đồng đến 4.000.000 đồng, trừ tổng 4 điểm, "
    f"theo {C_LIGHT} và {C_SPEED}."
)


def run(text: str, looks: list[Any], rows: list[str], cited: list[str]) -> AgentResult:
    result = Rig().start([*(look(x) for x in looks), fin(text, rows, cited)]).run()
    assert result.status == "answer"
    return result


def two(text: str) -> AgentResult:
    return run(
        text, [LOOK_LIGHT, LOOK_SPEED], [LIGHT_ID, SPEED_ID], [LIGHT_PID, SPEED_PID]
    )


def respond(result: AgentResult) -> AgentResponse:
    return agent_response(result, make_ctx(), CURRENT, "t", None, "multi_violation")


def test_rows_carry_the_name_and_vehicle_of_the_record() -> None:
    result = two(TEXT_TOTAL)
    records = {r.provision_id: r for r in make_ctx().records}
    for row in result.rows:
        record = records[row["provision_id"]]
        assert row["behavior_text"] == record.behavior_text
        assert row["vehicle_type"] == record.vehicle_type


def test_short_prose_is_the_summary_and_the_answer_adds_each_row() -> None:
    result = two(PROSE)
    assert result.summary == PROSE
    assert result.text.startswith(PROSE + "\n")
    lines = result.text[len(PROSE) :].strip().splitlines()
    assert len(lines) == 2
    for line, row, citation in zip(lines, result.rows, (C_LIGHT, C_SPEED), strict=True):
        assert {row["fine_min"], row["fine_max"]} <= set(parse_amounts(line).vnd)
        assert citation in line
        assert row["behavior_text"] in line


def test_added_rows_do_not_change_the_total_the_evaluation_reads() -> None:
    day = date(2025, 6, 1)
    assert parse_total(two(PROSE).text, day) == parse_total(PROSE, day)


def test_a_text_that_states_every_row_is_left_alone() -> None:
    text = (
        f"{PROSE}\n- Vượt đèn đỏ: 800.000 đồng đến 1.000.000 đồng.\n"
        "- Quá tốc độ: 2.000.000 đồng đến 3.000.000 đồng."
    )
    result = two(text)
    assert result.text == result.summary == text


def test_one_row_adds_no_line() -> None:
    result = run(TEXT_LIGHT, [LOOK_LIGHT], [LIGHT_ID], [LIGHT_PID])
    assert result.text == result.summary == TEXT_LIGHT


def test_periods_missing_from_the_prose_are_added_with_their_dates() -> None:
    prose = f"Mức phạt tăng dần theo {C_LIGHT}."
    result = run(
        prose, [LOOK_OLD, LOOK_LIGHT], [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID]
    )
    assert result.summary == prose
    lines = result.text[len(prose) :].strip().splitlines()
    assert len(lines) == 2
    for line, row in zip(lines, result.rows, strict=True):
        y, m, d = row["valid_from"].split("-")
        assert f"{d}/{m}/{y}" in line


def test_response_shows_the_summary_and_the_stated_total() -> None:
    out = respond(two(PROSE))
    assert out.summary == PROSE
    assert out.answer != PROSE
    assert out.total is not None and out.total["fine_max"] == 4_000_000


def test_no_total_when_the_text_states_none() -> None:
    # US-10 AC3: a third violation had no match, so the prose gives no total;
    # the sum of the two rows found must not reach the client
    result = two(f"Chưa tính được tổng vì một lỗi không có quy định; xem {C_LIGHT}.")
    assert result.total is not None  # the diagnostic for the evaluation stays
    assert respond(result).total is None


def test_the_committed_openapi_file_is_current() -> None:
    from luatgt.api.openapi import app_schema

    path = Path(__file__).parents[1] / "web" / "openapi.json"
    committed = json.loads(path.read_text(encoding="utf-8"))
    assert committed == app_schema(), "run: uv run python -m luatgt.api.openapi"
    assert "AgentResponse" in committed["components"]["schemas"]


@pytest.mark.parametrize("field", ["summary", "rows", "total", "steps", "route"])
def test_the_schema_names_the_agent_fields(field: str) -> None:
    assert field in AgentResponse.model_json_schema()["properties"]
