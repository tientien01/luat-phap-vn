"""The prose the UI shows and the full text the evaluation reads (SPEC §9,
§10, US-10 AC2/AC3; plan m9a step 7b)."""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from agent_support import (
    C_LIGHT,
    C_OLD,
    C_SPEED,
    CAR_LIGHT,
    CURRENT,
    D168,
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
    rid,
    violation,
)

from eval.metrics.agent import parse_total
from luatgt.agent.guard import _change_problems, row_view
from luatgt.agent.loop import AgentResult
from luatgt.api.agent import AgentResponse, agent_citations, agent_response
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


def test_periods_stated_without_dates_are_still_listed_with_them() -> None:
    # smoke run, C028: "trước đây chỉ từ ..." named no date for the old period
    prose = (
        f"Hiện nay phạt từ 800.000 đồng đến 1.000.000 đồng theo {C_LIGHT}; trước đây "
        f"từ 400.000 đồng đến 600.000 đồng theo {C_OLD}."
    )
    result = run(
        prose, [LOOK_OLD, LOOK_LIGHT], [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID]
    )
    assert "01/01/2020" in result.text and "01/01/2025" in result.text


def test_response_shows_the_summary_and_the_stated_total() -> None:
    out = respond(two(PROSE))
    assert out.summary == PROSE
    assert out.answer != PROSE
    assert out.total is not None and out.total["fine_max"] == 4_000_000


def test_each_row_has_a_source_card_even_when_finish_cites_one() -> None:
    result = run(PROSE, [LOOK_LIGHT, LOOK_SPEED], [LIGHT_ID, SPEED_ID], [LIGHT_PID])
    assert [c.provision_id for c in respond(result).citations] == [LIGHT_PID, SPEED_PID]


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


# --- prose without legal names, short row names (after the 7c smoke run) -----

BARE = "Bạn bị phạt tổng cộng từ 2.800.000 đồng đến 4.000.000 đồng và trừ tổng 4 điểm."
TWO = ([LOOK_LIGHT, LOOK_SPEED], [LIGHT_ID, SPEED_ID], [LIGHT_PID, SPEED_PID])


def rejected(text: str, looks: list[Any], rows: list[str], cited: list[str]) -> bool:
    script = [*(look(x) for x in looks), fin(text, rows, cited)]
    return Rig().start([*script, fin(text, rows, cited)]).run().status == "fallback"


def test_prose_over_several_rows_needs_no_citation_of_its_own() -> None:
    result = run(BARE, *TWO)
    assert result.summary == BARE
    assert C_LIGHT in result.text and C_SPEED in result.text


def test_prose_may_cite_one_row_and_state_the_amounts_of_another() -> None:
    # smoke run, C005: the uncited old amount was "not in the sources"
    prose = (
        "Trước năm 2025 phạt từ 400.000 đồng đến 600.000 đồng. "
        f"Nay phạt từ 800.000 đồng đến 1.000.000 đồng, theo {C_LIGHT}."
    )
    looks, rows = [LOOK_OLD, LOOK_LIGHT], [OLD_ID, LIGHT_ID]
    assert run(prose, looks, rows, [LIGHT_PID]).summary == prose
    swapped = prose.replace("800.000", "400.000").replace("1.000.000", "600.000")
    assert rejected(swapped, looks, rows, [LIGHT_PID])


def test_a_change_needs_a_row_of_each_period() -> None:
    # smoke run, C018: "đã tăng" with the current row only hid the old fine
    text = (
        "Mức phạt đã tăng: hiện nay là từ 800.000 đồng đến 1.000.000 đồng, cao hơn "
        f"mức áp dụng trước năm 2025, theo {C_LIGHT}."
    )
    assert rejected(text, [LOOK_OLD, LOOK_LIGHT], [LIGHT_ID], [LIGHT_PID])
    looks, rows = [LOOK_OLD, LOOK_LIGHT], [OLD_ID, LIGHT_ID]
    assert run(text, looks, rows, [LIGHT_PID]).summary == text


def test_one_row_still_needs_its_citation() -> None:
    text = "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng."
    assert rejected(text, [LOOK_LIGHT], [LIGHT_ID], [LIGHT_PID])


def test_a_number_from_no_row_is_still_rejected() -> None:
    assert rejected(BARE.replace("2.800.000", "2.700.000"), *TWO)


def test_a_range_joined_from_two_rows_is_rejected() -> None:
    # smoke run, C035: 3–5 and 4–6 million of two periods became "3 to 6"
    text = "Trước đây mức phạt là từ 400.000 đồng đến 1.000.000 đồng."
    assert rejected(
        text, [LOOK_OLD, LOOK_LIGHT], [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID]
    )
    joined = "Trước đây mức phạt là từ 400.000 đến 1.000.000 đồng."
    assert rejected(
        joined, [LOOK_OLD, LOOK_LIGHT], [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID]
    )


def named(names: list[str]) -> AgentResult:
    call = fin(BARE, [LIGHT_ID, SPEED_ID], [LIGHT_PID, SPEED_PID], names=names)
    return Rig().start([look(LOOK_LIGHT), look(LOOK_SPEED), call]).run()


def test_rows_take_the_short_names_of_finish() -> None:
    result = named(["Vượt đèn đỏ", "Chạy quá tốc độ"])
    assert [r["name"] for r in result.rows] == ["Vượt đèn đỏ", "Chạy quá tốc độ"]
    assert "- Vượt đèn đỏ" in result.text


@pytest.mark.parametrize(
    "names",
    [
        [],
        ["Vượt đèn đỏ"],
        ["Vượt đèn đỏ", " "],
        ["Vượt đèn đỏ", "Phạt 9.000.000 đồng"],
        ["Vượt đèn đỏ", "Quá tốc độ (2020-2024)"],
    ],
    ids=["none", "too-few", "blank", "with-an-amount", "with-a-year"],
)
def test_unusable_names_are_left_out(names: list[str]) -> None:
    result = named(names)
    assert result.status == "answer"
    assert result.rows[1]["name"] is None
    assert result.rows[1]["behavior_text"] in result.text


# --- independent review of the 7c diff ---------------------------------------

BOTH = ([LOOK_OLD, LOOK_LIGHT], [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID])


def test_a_missing_name_does_not_shift_the_others_onto_wrong_rows() -> None:
    result = named(["Chạy quá tốc độ"])  # the first row's name is missing
    assert [r["name"] for r in result.rows] == [None, None]


def test_naming_the_period_of_a_past_fine_is_not_a_change() -> None:
    text = (
        f"Phạt từ 400.000 đồng đến 600.000 đồng, theo {C_OLD}. "
        "Đây là mức áp dụng trước ngày 01/01/2025."
    )
    assert run(text, [LOOK_OLD], [OLD_ID], [OLD_PID]).summary == text


@pytest.mark.parametrize(
    "text",
    [
        "Mức phạt lỗi này đã tăng từ ngày 01/01/2025.",
        "Mức phạt không giảm: nay cao hơn trước.",
        "Trước đây phạt 400 - 600 nghìn đồng.",
    ],
)
def test_a_true_change_or_range_is_accepted(text: str) -> None:
    assert run(text, *BOTH).summary == text


@pytest.mark.parametrize(
    "text",
    [
        "Mức phạt lỗi này đã giảm từ ngày 01/01/2025.",
        "Mức phạt lỗi này đã tăng từ ngày 01/01/2024.",
        "Mức phạt giảm từ ngày 01/01/2025.",
        "Hiện nay mức phạt thấp hơn trước.",
        "Trước đây mức phạt là từ 400 nghìn đến 1 triệu đồng.",
        "Trước đây mức phạt là 400.000 - 1.000.000 đồng.",
        "Trước đây mức phạt là 400.000đ đến 1.000.000đ.",
    ],
)
def test_a_false_change_or_joined_range_is_rejected(text: str) -> None:
    assert rejected(text, *BOTH)


def test_a_change_without_any_row_is_rejected() -> None:
    text = f"Mức phạt đã tăng từ ngày 01/01/2025, theo {C_LIGHT}."
    assert rejected(text, [LOOK_OLD, LOOK_LIGHT], [], [LIGHT_PID])


def test_two_versions_of_one_provision_have_a_source_card_each() -> None:
    old = replace(CAR_LIGHT, valid_from=date(2020, 1, 1), valid_to=date(2025, 1, 1))
    ctx = replace(make_ctx(), records=[CAR_LIGHT, old])
    cards = agent_citations(ctx, [LIGHT_PID], None, {rid(old), LIGHT_ID})
    assert [c.valid_from for c in cards] == [date(2020, 1, 1), date(2025, 1, 1)]
    assert len(agent_citations(ctx, [LIGHT_PID], None, {rid(old)})) == 1


STEPS = [  # flat at the last step: 100-200k, 600k-1tr, 600k-1tr
    replace(CAR_LIGHT, fine_min=100_000, fine_max=200_000,
            valid_from=date(2016, 8, 1), valid_to=date(2020, 1, 1)),
    replace(CAR_LIGHT, fine_min=600_000, fine_max=1_000_000,
            valid_from=date(2020, 1, 1), valid_to=date(2025, 1, 1)),
    replace(CAR_LIGHT, fine_min=600_000, fine_max=1_000_000),
]  # fmt: skip


@pytest.mark.parametrize(
    ("text", "ok"),
    [
        ("Mức phạt đã tăng từ ngày 01/01/2020.", True),
        ("Từ ngày 01/08/2016 đến nay, mức phạt đã tăng.", True),
        ("Mức phạt đã tăng từ ngày 01/01/2025.", False),  # unchanged then
        ("Mức phạt đã tăng từ ngày 01/08/2016.", False),  # nothing before it
        ("Mức phạt đã giảm từ ngày 01/01/2020.", False),
    ],
)
def test_the_day_of_a_change_is_the_day_the_fine_changed(text: str, ok: bool) -> None:
    assert (not _change_problems(text, STEPS)) is ok


@pytest.mark.parametrize(
    "text",
    [
        "Mức phạt không thay đổi so với trước.",
        "Mức phạt hiện nay không cao hơn trước.",
        "Mức phạt không hề tăng so với trước đây.",
        "Mức phạt tăng lên nếu gây tai nạn.",
    ],
)
def test_no_change_or_a_condition_is_not_a_claim_of_change(text: str) -> None:
    assert _change_problems(text, [CAR_LIGHT]) == []


def test_a_row_carries_the_other_sanctions_verbatim() -> None:
    # US-10 AC1: confiscation and the like reach the UI, word for word
    taken = "Thực hiện hành vi quy định tại điểm a khoản 2 Điều này bị tịch thu xe."
    r = violation(f"{D168}#D6.K2.a", other_penalties=(taken,))
    assert row_view(r)["other_penalties"] == [taken]
    assert row_view(CAR_LIGHT)["other_penalties"] == []
