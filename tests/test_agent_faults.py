"""Fault-injection suite of the M9a step 4 agent loop (SPEC 17.7: 100% pass).

Source: docs/plans/completed/m9a-agent-mcp.md "Step 4 detail: agent loop",
"Fault-injection suite" items 1-24 (test_fault_NN_*), plus docs/product/agent.md
17.3-17.4. The tools' real `call()` runs over fake records; the driver is a
`FakeToolChat`; the clock and `sleep` are fakes, so nothing really waits.
"""

from collections.abc import Callable
from typing import Any

import pytest
from agent_support import (
    CURRENT,
    FAST_PATH_TEXT,
    FORCED,
    LIGHT_ID,
    LIGHT_PID,
    LOOK_LIGHT,
    LOOK_OLD,
    LOOK_SPEED,
    OLD_ID,
    OLD_PID,
    QUESTION,
    SPEED_ID,
    SPEED_PID,
    TEXT_LIGHT,
    TEXT_REFUSAL,
    TEXT_REFUSAL_BAD,
    TEXT_TOTAL,
    TEXT_TWO_PERIODS,
    TEXT_TWO_PERIODS_SUM,
    Rig,
    Spy,
    advancing,
    bad_request,
    call_names,
    connection,
    fin,
    fin_bad,
    fin_light,
    fin_refusal,
    look,
    rate_limit,
    reply,
    run_script,
    search,
    server_error,
    tcall,
    timeout,
    tool_messages,
)

from luatgt.agent.loop import Agent, AgentResult, Budget
from luatgt.agent.tools import agent_tools, openai_tools
from luatgt.llm import ToolReply


def assert_fallback(rig: Rig, result: AgentResult, reason: str) -> None:
    assert result.status == "fallback"
    assert result.fallback_reason == reason
    assert result.fallback is not None
    assert result.fallback.text == FAST_PATH_TEXT
    assert result.total is None  # a partial total is never returned
    # the fast path gets the last user message
    assert rig.fallback_calls == [(QUESTION, CURRENT, None)]


def tool_msg_for(messages: list[dict[str, Any]], call_id: str) -> dict[str, Any]:
    (m,) = [m for m in tool_messages(messages) if m["tool_call_id"] == call_id]
    return m


def llm_steps(result: AgentResult, status: str | None = None) -> list[Any]:
    return [
        s
        for s in result.steps
        if s.kind == "llm" and (status is None or s.status == status)
    ]


# 1 ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "make_error",
    [rate_limit, timeout, connection, server_error],
    ids=lambda f: f.__name__,
)
def test_fault_01_retryable_error_then_success(
    make_error: Callable[[], Exception],
) -> None:
    rig, result = run_script([make_error(), look(), fin_light()])
    assert result.status == "answer"
    assert result.text == TEXT_LIGHT
    assert rig.sleeps == [1.0]
    assert len(llm_steps(result, "retry")) == 1
    assert rig.fallback_calls == []


def test_fault_01_backoff_is_one_then_two_seconds() -> None:
    rig, result = run_script([rate_limit(), rate_limit(), look(), fin_light()])
    assert result.status == "answer"
    assert rig.sleeps == [1.0, 2.0]
    assert len(llm_steps(result, "retry")) == 2


def test_fault_01_third_failure_gives_up() -> None:
    rig, result = run_script([rate_limit(), rate_limit(), rate_limit(), look()])
    assert_fallback(rig, result, "llm_error")
    assert rig.sleeps == [1.0, 2.0]
    assert len(rig.snaps) == 3


# 2 ---------------------------------------------------------------------------


def test_fault_02_timeouts_until_the_deadline() -> None:
    rig = Rig()

    def timing_out(messages: list[Any]) -> ToolReply:
        # a real timeout lasts as long as the timeout it was given
        rig.clock.advance(rig.driver.calls[-1].timeout)
        raise timeout()

    rig.start([timing_out] * 6)
    result = rig.run()
    assert_fallback(rig, result, "llm_error")
    assert rig.clock.t - rig.start_time <= 45.0
    assert len(rig.snaps) <= 3
    for sleep_s in rig.sleeps:
        assert sleep_s in (1.0, 2.0)


# 3 ---------------------------------------------------------------------------


def test_fault_03_non_retryable_error_falls_back_at_once() -> None:
    rig, result = run_script([bad_request(), look()])
    assert_fallback(rig, result, "llm_error")
    assert rig.sleeps == []
    assert len(rig.snaps) == 1


# 4 ---------------------------------------------------------------------------

BAD_CALLS = {
    "invalid_json": ("lookup_violation", "{not json"),
    "unknown_tool": ("no_such_tool", "{}"),
    "extra_field": ("lookup_violation", {**LOOK_LIGHT, "bogus": 1}),
}


@pytest.mark.parametrize("kind", list(BAD_CALLS))
def test_fault_04_bad_call_gets_error_envelope_then_model_corrects(kind: str) -> None:
    name, args = BAD_CALLS[kind]
    bad = tcall(name, args)
    rig, result = run_script([reply(bad), look(), fin_light()])
    assert result.status == "answer"
    assert result.text == TEXT_LIGHT
    msg = tool_msg_for(rig.snaps[1], bad.id)
    assert "error" in msg["content"]
    assert rig.fallback_calls == []


# 5 ---------------------------------------------------------------------------


def test_fault_05_backend_raises_and_the_loop_goes_on() -> None:
    spy = Spy(fail_first_match=True)
    rig = Rig(spy=spy)
    first = tcall("lookup_violation", LOOK_LIGHT)
    rig.start(
        [
            reply(first),
            look({"behaviors": ["đèn tín hiệu"], "as_of": "2025-06-01"}),
            fin_light(),
        ]
    )
    result = rig.run()
    assert result.status == "answer"
    assert "error" in tool_msg_for(rig.snaps[1], first.id)["content"]
    assert len(spy.match_calls) == 2


# 6 ---------------------------------------------------------------------------


def test_fault_06_never_finishes_steps_budget() -> None:
    rig, result = run_script([search(n) for n in range(1, 13)])
    assert_fallback(rig, result, "steps")
    assert result.tool_steps <= 8
    assert len(rig.spy.search_calls) <= 8  # the 9th call is not run
    assert len(rig.snaps) <= 9


# 7 ---------------------------------------------------------------------------


def test_fault_07_usage_over_the_token_budget() -> None:
    rig, result = run_script([look(pt=29_000, ct=2_000), fin_light()])
    assert_fallback(rig, result, "tokens")
    assert len(rig.snaps) == 1


# 8 ---------------------------------------------------------------------------


def test_fault_08_slow_model() -> None:
    rig = Rig()
    rig.start([advancing(rig, 50.0, look()), fin_light()])
    result = rig.run()
    assert_fallback(rig, result, "time")
    assert len(rig.snaps) == 1


# 9 ---------------------------------------------------------------------------


def test_fault_09_unbacked_amount_rejected_then_corrected() -> None:
    bad = fin_bad()
    rig, result = run_script([look(), bad, fin_light()])
    assert result.status == "answer"
    assert result.text == TEXT_LIGHT
    assert [r["result_id"] for r in result.rows] == [LIGHT_ID]
    (finish_call,) = bad.tool_calls
    # the model was told, as the finish tool result, before its next call
    assert tool_msg_for(rig.snaps[2], finish_call.id)["content"]
    assert len(rig.snaps) == 3


def test_fault_09_rows_come_from_the_records() -> None:
    _, result = run_script([look(), fin_light()])
    (row,) = result.rows
    assert row["result_id"] == LIGHT_ID
    assert (row["fine_min"], row["fine_max"], row["points"]) == (800_000, 1_000_000, 4)
    assert row["citation"]


# 10 --------------------------------------------------------------------------

BAD_FINISHES = {
    "row_never_returned": lambda: fin(TEXT_LIGHT, [SPEED_ID], [LIGHT_PID]),
    "row_invented": lambda: fin(
        TEXT_LIGHT, ["viol:invented@2025-01-01:car"], [LIGHT_PID]
    ),
    "citation_not_seen": lambda: fin(TEXT_LIGHT, [LIGHT_ID], [LIGHT_PID, SPEED_PID]),
    "citation_invented": lambda: fin(
        TEXT_LIGHT, [LIGHT_ID], [LIGHT_PID, "168/2024/NĐ-CP#D99.K9.z"]
    ),
}


@pytest.mark.parametrize("kind", list(BAD_FINISHES))
def test_fault_10_unseen_row_or_citation_rejected(kind: str) -> None:
    rig, result = run_script([look(), BAD_FINISHES[kind](), fin_light()])
    assert result.status == "answer"
    assert [r["result_id"] for r in result.rows] == [LIGHT_ID]
    assert SPEED_PID not in result.citations
    assert len(rig.snaps) == 3  # the bad finish went back to the model


# 11 --------------------------------------------------------------------------


def test_fault_11_two_rejected_finishes_fall_back() -> None:
    rig, result = run_script([look(), fin_bad(), fin_bad(), fin_light()])
    assert_fallback(rig, result, "rejected")
    assert len(rig.snaps) == 3
    assert result.rows == []


# 12 --------------------------------------------------------------------------


def test_fault_12_text_without_a_call_gets_one_nudge() -> None:
    rig, result = run_script([reply(content="Để tôi nghĩ đã."), look(), fin_light()])
    assert result.status == "answer"
    assert result.text == TEXT_LIGHT
    # an LLM call, not a tool step: lookup + finish only
    assert result.tool_steps == 2
    assert len(rig.snaps) == 3


def test_fault_12_text_twice_is_a_format_fallback() -> None:
    rig, result = run_script(
        [reply(content="một"), reply(content="hai"), look(), fin_light()]
    )
    assert_fallback(rig, result, "format")
    assert result.tool_steps == 0
    assert len(rig.snaps) == 2


# 13 --------------------------------------------------------------------------


def test_fault_13_several_calls_in_one_reply_run_in_order() -> None:
    c1 = tcall("lookup_violation", LOOK_LIGHT)
    c2 = tcall("lookup_violation", LOOK_SPEED)
    c3 = tcall(
        "compute_total_fine",
        {"result_ids": [LIGHT_ID, SPEED_ID], "as_of": "2025-06-01"},
    )
    rig, result = run_script(
        [
            reply(c1, c2, c3),
            fin(TEXT_TOTAL, [LIGHT_ID, SPEED_ID], [LIGHT_PID, SPEED_PID]),
        ]
    )
    assert result.status == "answer"
    assert result.tool_steps == 4  # 3 calls + finish
    messages = rig.snaps[1]
    at = next(
        i
        for i, m in enumerate(messages)
        if any(c["id"] == c1.id for c in m.get("tool_calls") or [])
    )
    assert [c["id"] for c in messages[at]["tool_calls"]] == [c1.id, c2.id, c3.id]
    following = messages[at + 1 : at + 4]
    assert [m["role"] for m in following] == ["tool"] * 3
    assert [m["tool_call_id"] for m in following] == [c1.id, c2.id, c3.id]
    assert result.total is not None
    assert {k: result.total[k] for k in ("fine_min", "fine_max", "points")} == {
        "fine_min": 2_800_000,
        "fine_max": 4_000_000,
        "points": 4,
    }


def test_every_tool_call_gets_exactly_one_tool_message() -> None:
    _rig, result = run_script([look(), reply(tcall("nope", "{}")), fin_light()])
    ids = [
        c["id"]
        for m in result.messages
        if m.get("role") == "assistant"
        for c in (m.get("tool_calls") or [])
    ]
    replied = [m["tool_call_id"] for m in tool_messages(result.messages)]
    assert sorted(ids) == sorted(replied)
    assert len(set(replied)) == len(replied)


# 14 --------------------------------------------------------------------------


def two_period_lookups() -> ToolReply:
    return reply(
        tcall("lookup_violation", LOOK_OLD), tcall("lookup_violation", LOOK_LIGHT)
    )


def test_fault_14_rows_from_two_periods_each_at_own_date_no_total() -> None:
    _, result = run_script(
        [
            two_period_lookups(),
            fin(TEXT_TWO_PERIODS, [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID]),
        ]
    )
    assert result.status == "answer"
    assert result.total is None
    assert sorted(r["result_id"] for r in result.rows) == sorted([OLD_ID, LIGHT_ID])


def test_fault_14_no_total_exists_across_two_periods() -> None:
    bad = fin(TEXT_TWO_PERIODS_SUM, [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID])
    bad_again = fin(TEXT_TWO_PERIODS_SUM, [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID])
    rig, result = run_script([two_period_lookups(), bad, bad_again])
    assert_fallback(rig, result, "rejected")


# 15 --------------------------------------------------------------------------


def test_fault_15_hybrid_uses_and_checks_the_writers_finish() -> None:
    rig = Rig()
    rig.start([look(), fin_bad()], writer=[fin_light()])
    result = rig.run()
    assert result.status == "answer"
    assert result.text == TEXT_LIGHT  # the driver's bad text was never checked in
    assert rig.writer is not None
    assert len(rig.writer.calls) == 1
    assert rig.writer.calls[0].tool_choice == FORCED


def test_fault_15_hybrid_writers_bad_finish_is_not_accepted() -> None:
    rig = Rig()
    rig.start(
        [look(), fin_light(), fin_light(), fin_light()],
        writer=[fin_bad(), fin_bad(), fin_bad()],
    )
    result = rig.run()
    assert "5.000.000" not in result.text


# 16 --------------------------------------------------------------------------


def test_fault_16_refusal_finish() -> None:
    _, result = run_script([fin_refusal()])
    assert result.status == "refusal"
    assert result.text == TEXT_REFUSAL
    assert result.rows == []


def test_fault_16_amount_in_a_refusal_is_still_checked() -> None:
    _, result = run_script([fin_refusal(TEXT_REFUSAL_BAD), fin_refusal()])
    assert result.status == "refusal"
    assert result.text == TEXT_REFUSAL


# 17 --------------------------------------------------------------------------


@pytest.mark.parametrize("cause", ["llm_error", "steps"])
def test_fault_17_fallback_exception_propagates(cause: str) -> None:
    rig = Rig()

    def boom(question: str, current: Any, as_of: Any) -> Any:
        raise RuntimeError("fast path down")

    script: list[Any] = (
        [bad_request()] if cause == "llm_error" else [search(n) for n in range(1, 13)]
    )
    rig.start(script)
    agent = Agent(
        rig.ctx, rig.driver, boom, clock=rig.clock, sleep=rig.sleep, budget=Budget()
    )
    with pytest.raises(RuntimeError, match="fast path down"):
        agent.run([{"role": "user", "content": QUESTION}], CURRENT)


# 18 --------------------------------------------------------------------------


def seven_steps() -> list[Any]:
    return [look(), *[search(n) for n in range(1, 7)]]


def test_fault_18_eighth_call_is_forced_to_finish_and_good_finish_answers() -> None:
    rig, result = run_script([*seven_steps(), fin_light(), fin_light()])
    assert result.status == "answer"
    assert result.text == TEXT_LIGHT
    assert len(rig.snaps) == 8
    assert rig.driver.calls[7].tool_choice == FORCED
    assert all(c.tool_choice != FORCED for c in rig.driver.calls[:7])
    assert any(s.kind == "llm" and s.forced for s in result.steps)


def test_fault_18_forced_bad_finish_is_rejected() -> None:
    rig, result = run_script([*seven_steps(), fin_bad(), fin_light()])
    assert_fallback(rig, result, "rejected")
    assert len(rig.snaps) == 8


# 19 --------------------------------------------------------------------------


def test_fault_19_less_than_ten_seconds_left_forces_finish() -> None:
    rig = Rig()
    rig.start([advancing(rig, 38.0, look()), fin_light()])
    result = rig.run()
    assert result.status == "answer"
    assert rig.driver.calls[0].tool_choice != FORCED
    assert rig.driver.calls[1].tool_choice == FORCED
    assert rig.driver.calls[1].timeout <= 7.0 + 1e-9


# 20 --------------------------------------------------------------------------


def test_fault_20_batch_over_the_step_budget_runs_none() -> None:
    batch = [
        tcall("search_provisions", {"query": f"lô {i}", "as_of": "2025-06-01"})
        for i in range(3)
    ]
    script = [look(), *[search(n) for n in range(1, 6)], reply(*batch), fin_light()]
    rig, result = run_script(script)
    assert result.status == "answer"
    assert len(rig.spy.search_calls) == 5  # none of the batch ran
    assert rig.driver.calls[7].tool_choice == FORCED
    assert rig.driver.calls[6].tool_choice != FORCED
    # every call of the batch still got a tool message, saying it was not run
    for c in batch:
        assert tool_msg_for(rig.snaps[7], c.id)["content"]
    assert result.tool_steps == 7  # lookup, 5 searches, finish


# 21 --------------------------------------------------------------------------


def test_fault_21_repeated_call_gets_the_first_envelope_with_a_note() -> None:
    c1 = tcall("lookup_violation", LOOK_LIGHT)
    reordered = {"as_of": LOOK_LIGHT["as_of"], "behaviors": LOOK_LIGHT["behaviors"]}
    c2 = tcall("lookup_violation", reordered)
    rig, result = run_script([reply(c1), reply(c2), fin_light()])
    assert result.status == "answer"
    first = tool_msg_for(rig.snaps[2], c1.id)["content"]
    second = tool_msg_for(rig.snaps[2], c2.id)["content"]
    assert "đã gọi y hệt" in second
    assert "đã gọi y hệt" not in first
    assert LIGHT_ID in first
    assert LIGHT_ID in second
    assert len(rig.spy.match_calls) == 1  # the backend ran once
    assert result.tool_steps == 3  # a repeat still counts as a step


def test_fault_21_third_identical_call_is_stuck() -> None:
    rig, result = run_script([look(), look(), look(), fin_light()])
    assert_fallback(rig, result, "stuck")
    assert len(rig.snaps) <= 3


# 22 --------------------------------------------------------------------------


def resolve_date_pair(
    messages: list[dict[str, Any]],
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    for i, m in enumerate(messages):
        for c in m.get("tool_calls") or []:
            if m.get("role") == "assistant" and c["function"]["name"] == "resolve_date":
                tools = [
                    t
                    for t in tool_messages(messages[i + 1 :])
                    if t["tool_call_id"] == c["id"]
                ]
                assert len(tools) == 1
                return m, tools[0]
    return None


def test_fault_22_prefill_date_puts_resolve_date_in_the_first_call() -> None:
    rig, result = run_script([fin_refusal()])
    pair = resolve_date_pair(rig.snaps[0])
    assert pair is not None
    assert pair[1]["content"]
    assert result.tool_steps == 1  # the prefilled call is not a step


def test_fault_22_prefill_off_has_no_resolve_date() -> None:
    rig, result = run_script([fin_refusal()], prefill_date=False)
    assert "resolve_date" not in call_names(rig.snaps[0])
    assert resolve_date_pair(rig.snaps[0]) is None
    assert result.tool_steps == 1


# 23 --------------------------------------------------------------------------


def test_fault_23_estimated_prompt_over_the_budget_stops_before_the_call() -> None:
    rig, result = run_script([look(pt=20_000, ct=100), fin_light()])
    assert_fallback(rig, result, "tokens")
    assert len(rig.snaps) == 1  # the second call was never sent


def test_fault_23_a_prompt_that_fits_goes_on() -> None:
    rig, result = run_script([look(pt=5_000, ct=100), fin_light(pt=6_000)])
    assert result.status == "answer"
    assert len(rig.snaps) == 2


# 24 --------------------------------------------------------------------------


def test_fault_24_null_optionals_become_their_defaults() -> None:
    args = {
        "behaviors": LOOK_LIGHT["behaviors"],
        "vehicle_type": None,
        "as_of": LOOK_LIGHT["as_of"],
        "limit": None,
        "response_format": None,
    }
    call = tcall("lookup_violation", args)
    rig, result = run_script([reply(call), fin_light()])
    assert result.status == "answer"
    content = tool_msg_for(rig.snaps[1], call.id)["content"]
    assert LIGHT_ID in content  # the lookup ran; null was not a validation error


def test_fault_24_strict_schemas_are_sent_by_default() -> None:
    rig, _ = run_script([fin_refusal()])
    assert rig.driver.calls[0].tools == agent_tools(strict=True)


def test_fault_24_strict_off_sends_the_plain_schemas() -> None:
    rig, _ = run_script([fin_refusal()], strict=False)
    assert rig.driver.calls[0].tools == openai_tools()


# Contract of the result and its event stream ---------------------------------


def test_events_one_per_step_and_step_fields() -> None:
    rig, result = run_script([rate_limit(), look(), fin_light()])
    # step 5: a tool step is announced as "running" before it ends (SSE)
    assert [e for e in rig.events if e.status != "running"] == result.steps
    running = [e for e in rig.events if e.status == "running"]
    assert running and all(e.kind == "tool" for e in running)
    for e in running:
        ended = next(s for s in result.steps if s.index == e.index)
        assert (ended.kind, ended.name) == ("tool", e.name)
        assert rig.events.index(e) < rig.events.index(ended)
    kinds = {s.kind for s in result.steps}
    assert {"llm", "tool", "check"} <= kinds
    assert kinds <= {"llm", "tool", "check", "fallback"}
    for s in result.steps:
        assert s.ended >= s.started
        assert isinstance(s.status, str)
        assert isinstance(s.forced, bool)


def test_fallback_is_a_step_and_an_event() -> None:
    rig, result = run_script([bad_request()])
    assert any(s.kind == "fallback" for s in result.steps)
    assert [e for e in rig.events if e.status != "running"] == result.steps


def test_usage_sums_every_llm_call() -> None:
    _, result = run_script(
        [look(pt=1_000, ct=40, cached=0), fin_light(pt=1_500, ct=60, cached=512)]
    )
    assert result.usage["prompt_tokens"] == 2_500
    assert result.usage["completion_tokens"] == 100
    assert result.usage["cached_tokens"] == 512
    assert result.usage["llm_calls"] == 2


def test_result_carries_transcript_and_prompt_version() -> None:
    _, result = run_script([look(), fin_light()])
    assert isinstance(result.prompt_version, str) and result.prompt_version
    assert result.citations
    assert call_names(result.messages)[-1] == "finish"
