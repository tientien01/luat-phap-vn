"""A comparison without a date covers the whole corpus on the agent path too.

Source: US-03 AC1 and AC3 (docs/product/user-stories.md); plan m9a step 8.
"""

import json
from dataclasses import replace
from datetime import date
from typing import Any

import pytest
from agent_support import (
    CURRENT,
    D100,
    D168,
    Rig,
    fin,
    fin_refusal,
    look,
    make_ctx,
    reply,
    rid,
    tcall,
    violation,
)

from eval.metrics.agent import period_gaps
from luatgt.agent.guard import missing_periods, with_uncovered
from luatgt.agent.tools import call, whole_corpus

UNDATED = "Mức phạt vượt đèn đỏ hiện nay và trước đây thay đổi thế nào?"
DATED = "Mức phạt vượt đèn đỏ thay đổi thế nào từ năm 2020 đến nay?"
EARLIEST = date(2013, 7, 1)  # `make_ctx`


def resolved(question: str, **kw: Any) -> tuple[dict[str, Any], Any]:
    """What the first model call sees of `resolve_date`, and the result."""
    rig = Rig().start([fin_refusal()])
    result = rig.run(question=question, **kw)
    seen = [m for m in rig.snaps[0] if m.get("role") == "tool"]
    return json.loads(seen[0]["content"])["data"], result


def test_undated_comparison_covers_the_corpus_and_names_each_decree() -> None:
    data, result = resolved(UNDATED, comparison=True)
    assert (data["from"], data["to"]) == (EARLIEST.isoformat(), CURRENT.isoformat())
    assert data["source"] == "default_corpus_range"
    starts = data["period_starts"]
    assert starts == sorted(set(starts))
    assert "2025-01-01" in starts
    assert result.period == (EARLIEST, CURRENT)


def test_a_future_record_is_no_period_start() -> None:
    late = violation("1/2028/NĐ-CP#D6.K1.a", valid_from=date(2028, 1, 1))
    now = violation(f"{D168}#D6.K1.b", valid_from=CURRENT)
    ctx = make_ctx(records=[late, now])
    env = whole_corpus(ctx, call(ctx, "resolve_date", {"question": UNDATED}))
    assert env.data["period_starts"] == [CURRENT.isoformat()]


@pytest.mark.parametrize(
    ("question", "comparison"), [(UNDATED, False), (DATED, True), (DATED, False)]
)
def test_other_questions_keep_their_date(question: str, comparison: bool) -> None:
    data, result = resolved(question, comparison=comparison)
    start = date(2020, 1, 1) if question == DATED else CURRENT
    assert result.period == (start, CURRENT)
    assert "period_starts" not in data


def test_a_date_the_user_picked_wins() -> None:
    day = date(2021, 6, 1)
    data, result = resolved(UNDATED, comparison=True, as_of=day)
    assert result.period == (day, day)
    assert "period_starts" not in data


def row(start: str, to: str | None, vehicle: str = "car") -> dict[str, Any]:
    return {"valid_from": start, "valid_to": to, "vehicle_type": vehicle}


SPAN = (EARLIEST, date(2026, 6, 1))
A = row("2016-08-01", "2020-01-01")
B = row("2020-01-01", "2025-01-01")
C = row("2025-01-01", None)


def test_period_gaps() -> None:
    assert period_gaps([C, A, B], SPAN) == []  # records start 2016-08-01
    assert period_gaps([A, C], SPAN) == ["2020-01-01..2024-12-31"]
    assert period_gaps([B, C], SPAN) == ["2016-08-01..2019-12-31"]
    assert period_gaps([A, B], SPAN) == ["2025-01-01..2026-06-01"]
    bike = [row("2025-01-01", None, "motorbike")]
    assert period_gaps([A, B, C, *bike], SPAN) == ["2016-08-01..2024-12-31"]


def test_period_gaps_only_for_a_comparison() -> None:
    assert period_gaps([C, C], (CURRENT, CURRENT)) is None
    assert period_gaps([C], SPAN) is None
    assert period_gaps([A, C], None) is None


# --- the rows of a comparison leave no period out (US-03 AC1) --------------------

ACT = "Không chấp hành hiệu lệnh của đèn tín hiệu"
OLD = violation(
    f"{D100}#D5.K1.a", behavior_text=ACT, fine_min=300_000, fine_max=400_000,
    valid_from=date(2020, 1, 1), valid_to=date(2022, 1, 1),
)  # fmt: skip
MID = violation(
    f"{D100}#D5.K1.a", behavior_text=ACT + ";", fine_min=500_000, fine_max=600_000,
    valid_from=date(2022, 1, 1), valid_to=date(2025, 1, 1),
)  # fmt: skip
NOW = violation(f"{D168}#D6.K2.a", behavior_text=ACT, fine_min=800_000)
ROSE = "Mức phạt lỗi này đã tăng từ ngày 01/01/2025."
UNCOVERED = "Câu trả lời này chưa bao gồm giai đoạn từ 01/01/2022 đến 31/12/2024."


def at(day: str) -> Any:
    return look({"behaviors": [ACT], "as_of": day})


def compare(script: list[Any], records: list[Any], **kw: Any) -> tuple[Rig, Any]:
    rig = Rig(make_ctx(records=records, corpus_ids=set())).start(script)
    return rig, rig.run(question=UNDATED, **{"comparison": True, **kw})


def told(rig: Rig) -> list[str]:
    tools = [m["content"] for m in rig.snaps[-1] if m.get("role") == "tool"]
    return [t for t in tools if t.startswith("chưa xong")]


def test_code_adds_the_amended_version_with_its_name() -> None:
    done = fin(ROSE, [rid(OLD), rid(NOW)], names=["Vượt đèn đỏ", "Đèn đỏ nay"])
    script = [at("2020-01-01"), at("2025-01-01"), done]
    rig, result = compare(script, [OLD, MID, NOW])
    assert [r["result_id"] for r in result.rows] == [rid(OLD), rid(NOW), rid(MID)]
    assert result.rows[2]["name"] == "Vượt đèn đỏ"
    assert "500.000 đồng" in result.text
    assert told(rig) == []


def test_no_version_is_added_outside_a_comparison() -> None:
    done = fin(ROSE, [rid(OLD), rid(NOW)])
    script = [at("2020-01-01"), at("2025-01-01"), done]
    _, result = compare(script, [OLD, MID, NOW], comparison=False)
    assert [r["result_id"] for r in result.rows] == [rid(OLD), rid(NOW)]


def test_a_reworded_version_is_asked_for_not_added() -> None:
    other = violation(
        MID.provision_id, behavior_text="Dừng xe trên cầu",
        valid_from=MID.valid_from, valid_to=MID.valid_to,
    )  # fmt: skip
    done = fin(ROSE, [rid(OLD), rid(NOW)])
    script = [at("2020-01-01"), at("2025-01-01"), done, done]
    rig, result = compare(script, [OLD, other, NOW])
    (message,) = told(rig)
    assert "2022-01-01 đến 2024-12-31" in message
    # said once: the same rows again are accepted, the act may not exist then
    assert result.status == "answer"
    assert len(result.rows) == 2


def test_an_invented_row_brings_no_version_in() -> None:
    done = fin(ROSE, [rid(OLD), rid(NOW)])  # OLD was never returned by a tool
    _, result = compare([at("2025-01-01"), done, done], [OLD, MID, NOW])
    assert result.status == "fallback"


def test_no_reminder_without_steps_left_to_use_it() -> None:
    from luatgt.agent.loop import Budget

    rig = Rig(make_ctx(records=[OLD, NOW], corpus_ids=set()))
    script = [at("2020-01-01"), at("2025-01-01"), fin(ROSE, [rid(OLD), rid(NOW)])]
    rig.start(script, budget=Budget(steps=4))
    assert rig.run(question=UNDATED, comparison=True).status == "answer"
    assert told(rig) == []


def test_missing_periods_agrees_with_the_eval_metric() -> None:
    last = date(2026, 6, 1)
    assert missing_periods([OLD, MID, NOW], OLD.valid_from, last) == []
    assert missing_periods([OLD, NOW], OLD.valid_from, last) == [
        (date(2022, 1, 1), date(2024, 12, 31))
    ]
    bike = violation(f"{D168}#D7.K1.a", vehicle_type="motorbike")
    assert missing_periods([OLD, MID, NOW, bike], OLD.valid_from, last) == [
        (date(2020, 1, 1), date(2024, 12, 31))
    ]


def test_a_row_that_is_not_the_act_is_sent_back() -> None:
    # dev C028: no 2016 rule for the act, so the model showed another offence
    other = violation(
        f"{D100}#D46.K2", behavior_text="Vượt rào đường ngang hiệu lệnh khác",
        fine_min=300_000, valid_from=OLD.valid_from, valid_to=NOW.valid_from,
    )  # fmt: skip
    bad = fin(ROSE, [rid(other), rid(NOW)])
    good = fin(
        "Hiện nay phạt từ 800.000 đồng đến 2.000.000 đồng theo điểm a khoản 2 Điều 6 "
        f"Nghị định {D168}. Dữ liệu không ghi mức phạt cho thời kỳ trước 2025.",
        [rid(NOW)], [NOW.provision_id],
    )  # fmt: skip
    script = [at("2020-01-01"), at("2025-01-01"), bad, good]
    rig, result = compare(script, [other, NOW])
    sent_back = [m["content"] for m in rig.snaps[-1] if m.get("role") == "tool"][-1]
    assert rid(other) in sent_back
    assert rid(NOW) not in sent_back
    assert [r["result_id"] for r in result.rows] == [rid(NOW)]
    assert result.status == "answer"


# --- review of 2026-12-26 --------------------------------------------------------


def test_an_amount_only_in_an_unseen_version_is_refused() -> None:
    lie = fin("Mức phạt từ 500.000 đồng đến 600.000 đồng.", [rid(OLD), rid(NOW)])
    script = [at("2020-01-01"), at("2025-01-01"), lie, lie]
    _, result = compare(script, [OLD, MID, NOW])
    assert result.status == "fallback"


@pytest.mark.parametrize(
    ("claim", "peak"),
    [(ROSE, 900_000), ("Mức phạt lỗi này không thay đổi.", 500_000)],
)
def test_prose_an_added_version_contradicts_is_rewritten(claim: str, peak: int) -> None:
    old = replace(OLD, fine_min=800_000, fine_max=NOW.fine_max)
    if claim == ROSE:
        old = OLD
    mid = replace(MID, fine_min=peak, fine_max=3_000_000)
    first = fin(claim, [rid(old), rid(NOW)])
    fixed = fin(
        "Mức phạt đã tăng rồi giảm qua các thời kỳ."
        if claim == ROSE
        else "Mức phạt đã giảm rồi tăng qua các thời kỳ.",
        [rid(old), rid(mid), rid(NOW)],
    )
    script = [at("2020-01-01"), at("2025-01-01"), first, fixed]
    rig, result = compare(script, [old, mid, NOW])
    sent_back = [m["content"] for m in rig.snaps[-1] if m.get("role") == "tool"][-1]
    assert rid(mid) in sent_back  # the model is shown the row, with its fine
    assert str(peak) in sent_back
    assert result.status == "answer"
    assert len(result.rows) == 3


def test_missing_periods_ignores_what_lies_outside_the_span() -> None:
    # "năm 2017 khác gì hiện nay?": the rows go beyond the year on both sides
    then = violation(f"{D100}#D5.K1.a", valid_from=date(2016, 8, 1),
                     valid_to=date(2020, 1, 1))  # fmt: skip
    assert missing_periods([then, NOW], date(2017, 1, 1), date(2017, 12, 31)) == []


def test_a_record_for_any_vehicle_covers_the_others() -> None:
    anyone = replace(OLD, vehicle_type=None, valid_to=NOW.valid_from)
    assert missing_periods([anyone, NOW], OLD.valid_from, CURRENT) == []
    both = [row("2020-01-01", "2025-01-01"), row("2025-01-01", None)]
    both[0]["vehicle_type"] = None
    assert period_gaps(both, (OLD.valid_from, CURRENT)) == []


@pytest.mark.parametrize("trouble", ["time", "rejected"])
def test_an_accepted_answer_survives_a_failed_follow_up(trouble: str) -> None:
    done = fin(ROSE, [rid(OLD), rid(NOW)])
    bad = fin("Mức phạt là 7.000.000 đồng.", [rid(OLD), rid(NOW)])
    rig = Rig(make_ctx(records=[OLD, NOW], corpus_ids=set()))

    def late(_: Any) -> Any:
        rig.clock.advance(100)
        return done

    last = [late] if trouble == "time" else [done, bad, bad]
    rig.start([at("2020-01-01"), at("2025-01-01"), *last])
    result = rig.run(question=UNDATED, comparison=True)
    assert result.status == "answer"
    assert result.summary == f"{ROSE}\n\n{UNCOVERED}"


def test_the_question_not_the_model_decides_what_is_undated() -> None:
    again = reply(tcall("resolve_date", {"question": "hiện nay"}))
    rig = Rig().start([again, fin_refusal()])
    rig.run(question=DATED, comparison=True)
    tools = [m["content"] for m in rig.snaps[-1] if m.get("role") == "tool"]
    assert all("default_corpus_range" not in t for t in tools)


def test_a_count_of_changes_is_sent_back() -> None:
    counted = fin("Mức phạt đã tăng một lần, từ ngày 01/01/2025.", [rid(OLD), rid(NOW)])
    done = fin(ROSE, [rid(OLD), rid(NOW)])
    script = [at("2020-01-01"), at("2025-01-01"), counted, done]
    _, result = compare(script, [OLD, MID, NOW])
    assert result.status == "answer"
    assert result.summary == ROSE


# --- a period still left out is said (§17.3, Q16) --------------------------------


def test_an_answer_out_of_steps_says_which_period_it_leaves_out() -> None:
    # dev C041: no step left for the reminder, 2022-2024 missing and not said
    from luatgt.agent.loop import Budget

    rig = Rig(make_ctx(records=[OLD, NOW], corpus_ids=set()))
    script = [at("2020-01-01"), at("2025-01-01"), fin(ROSE, [rid(OLD), rid(NOW)])]
    rig.start(script, budget=Budget(steps=4))
    result = rig.run(question=UNDATED, comparison=True)
    assert result.summary == f"{ROSE}\n\n{UNCOVERED}"
    assert result.text.endswith(UNCOVERED)
    assert result.text.count(UNCOVERED) == 1


@pytest.mark.parametrize("comparison", [True, False])
def test_nothing_is_said_without_a_gap_or_a_comparison(comparison: bool) -> None:
    records = [OLD, MID, NOW] if comparison else [OLD, NOW]
    done = fin(ROSE, [rid(OLD), rid(NOW)])
    script = [at("2020-01-01"), at("2025-01-01"), done]
    _, result = compare(script, records, comparison=comparison)
    assert result.summary == ROSE
    assert "chưa bao gồm" not in result.text


def test_uncovered_names_the_vehicle_only_when_others_are_covered() -> None:
    first = OLD.valid_from
    bikes = [replace(r, vehicle_type="motorbike") for r in (OLD, NOW)]
    some = with_uncovered("A.", [OLD, MID, NOW, *bikes], first, CURRENT, CURRENT)
    assert some == f"A.\n\n{UNCOVERED[:-1]} (xe mô tô, xe gắn máy)."
    every = with_uncovered("A.", [OLD, NOW, *bikes], first, CURRENT, CURRENT)
    assert every == f"A.\n\n{UNCOVERED}"


def test_uncovered_up_to_today_and_several_gaps() -> None:
    first = date(2018, 1, 1)
    assert with_uncovered("A.", [MID], first, CURRENT, CURRENT) == (
        "A.\n\nCâu trả lời này chưa bao gồm giai đoạn từ 01/01/2018 đến 31/12/2021; "
        "từ 01/01/2025 đến nay."
    )


def test_uncovered_needs_rows() -> None:
    # a comparison of rules has no fine rows: nothing shows what it leaves out
    assert with_uncovered("A.", [], OLD.valid_from, CURRENT, CURRENT) == "A."
