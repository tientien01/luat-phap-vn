"""Regression tests for the accepted step 4 review findings, round 1 (A1-A10).

Source: the findings list given by the Lead for M9a step 4 (docs/plans/active/
m9a-agent-mcp.md "Step 4 detail") and docs/product/agent.md 17.3-17.4. Written
without reading the implementation; they target the pinned behavior only.
"""

import json
import sys
import types
from typing import Any, ClassVar

import openai
import pytest
from agent_support import (
    C_LIGHT,
    CORPUS,
    CURRENT,
    FORCED,
    LIGHT_ID,
    LIGHT_PID,
    LOOK_LIGHT,
    QUESTION,
    RECORDS,
    SPEED_ID,
    SPEED_PID,
    TEXT_LIGHT,
    TEXT_TOTAL,
    Rig,
    bad_request,
    fin,
    fin_bad,
    fin_light,
    look,
    make_ctx,
    rate_limit,
    reply,
    tcall,
    violation,
)

from luatgt import llm
from luatgt.agent import loop as agent_loop
from luatgt.agent.guard import Evidence, check_finish
from luatgt.agent.loop import Agent, Budget
from luatgt.agent.tools import FinishArgs, agent_tools, call
from luatgt.api import tracing
from luatgt.llm import AzureChat, ToolReply

D168 = "168/2024/NĐ-CP"
MOTO = violation(
    f"{D168}#D7.K7.c",
    vehicle_type="motorbike",
    behavior_text="Không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    fine_min=4_000_000,
    fine_max=6_000_000,
    points_deducted=4,
)
MOTO_ID = f"viol:{MOTO.provision_id}@2025-01-01:motorbike"
C_MOTO = f"điểm c khoản 7 Điều 7 Nghị định {D168}"
TEXT_SUM = f"Tổng: 4.800.000 đồng đến 7.000.000 đồng theo {C_LIGHT} và {C_MOTO}."
TEXT_EACH = (
    f"Ô tô: phạt từ 800.000 đồng đến 1.000.000 đồng theo {C_LIGHT}. "
    f"Xe máy: phạt từ 4.000.000 đồng đến 6.000.000 đồng theo {C_MOTO}."
)


def two_vehicle_ctx() -> Any:
    return make_ctx(records=(*RECORDS, MOTO), corpus_ids=CORPUS | {MOTO.provision_id})


# A1 ---------------------------------------------------------------------------


def test_a1_guard_rejects_a_sum_of_alternatives() -> None:
    ctx = two_vehicle_ctx()
    ev = Evidence()
    ev.add("lookup_violation", call(ctx, "lookup_violation", LOOK_LIGHT))
    args = FinishArgs(
        type="answer",
        text=TEXT_SUM,
        rows=[LIGHT_ID, MOTO_ID],
        citations=[LIGHT_PID, MOTO.provision_id],
    )
    assert not check_finish(ctx, args, ev).ok


def test_a1_rows_of_different_vehicles_have_no_total() -> None:
    rig = Rig(ctx=two_vehicle_ctx())
    rig.start(
        [
            look(),
            fin(TEXT_EACH, [LIGHT_ID, MOTO_ID], [LIGHT_PID, MOTO.provision_id]),
        ]
    )
    result = rig.run()
    assert result.status == "answer"
    assert result.total is None


def test_a1_a_sum_of_alternatives_is_rejected_in_the_loop() -> None:
    rig = Rig(ctx=two_vehicle_ctx())
    bad = fin(TEXT_SUM, [LIGHT_ID, MOTO_ID], [LIGHT_PID, MOTO.provision_id])
    rig.start([look(), bad, bad])
    result = rig.run()
    assert result.status == "fallback"
    assert result.fallback_reason == "rejected"


# A2 ---------------------------------------------------------------------------


def test_a2_empty_reply_is_stored_with_string_content_and_run_recovers() -> None:
    rig = Rig().start([ToolReply(None, ()), look(), fin_light()])
    result = rig.run()
    assert result.status == "answer"
    plain = [
        m
        for m in result.messages
        if m.get("role") == "assistant" and not m.get("tool_calls")
    ]
    assert plain
    for m in plain:
        assert isinstance(m.get("content"), str)
        assert m["content"]


# A3 ---------------------------------------------------------------------------


class FakeAzure:
    instances: ClassVar[list["FakeAzure"]] = []

    def __init__(self, **kw: Any) -> None:
        FakeAzure.instances.append(self)

    def with_options(self, **kw: Any) -> "FakeAzure":
        return self

    @property
    def chat(self) -> Any:
        resp = types.SimpleNamespace(choices=[], usage=None)
        return types.SimpleNamespace(
            completions=types.SimpleNamespace(create=lambda **kw: resp)
        )


def test_a3_malformed_reply_is_an_openai_error() -> None:
    assert issubclass(llm.MalformedReply, openai.OpenAIError)


def test_a3_chat_tools_raises_on_a_response_without_choices(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for k in (
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_OPENAI_API_VERSION",
    ):
        monkeypatch.setenv(k, "https://unit-test.example/" if "ENDPOINT" in k else "x")
    monkeypatch.setattr(openai, "AzureOpenAI", FakeAzure)
    chat = AzureChat("gpt-test")
    with pytest.raises(llm.MalformedReply):
        chat.chat_tools([{"role": "user", "content": "x"}], [], timeout=5.0)


def test_a3_malformed_reply_in_the_loop_is_an_llm_error_fallback() -> None:
    rig = Rig().start([llm.MalformedReply("no choices"), look(), fin_light()])
    result = rig.run()
    assert result.status == "fallback"
    assert result.fallback_reason == "llm_error"


# A4 ---------------------------------------------------------------------------


def test_a4_cut_batch_while_forced_ends_with_steps() -> None:
    two_finishes = reply(
        tcall(
            "finish",
            {"type": "answer", "text": TEXT_LIGHT, "rows": [], "citations": []},
        ),
        tcall(
            "finish",
            {"type": "answer", "text": TEXT_LIGHT, "rows": [], "citations": []},
        ),
    )
    script = [
        look(),
        *[
            reply(tcall("search_provisions", {"query": f"q{n}", "as_of": "2025-06-01"}))
            for n in range(6)
        ],
        two_finishes,
        fin_light(),
        fin_light(),
        fin_light(),
    ]
    rig = Rig().start(script)
    result = rig.run()
    assert result.status == "fallback"
    assert result.fallback_reason == "steps"
    assert rig.driver.calls[7].tool_choice == FORCED
    assert len(rig.snaps) <= 9  # at most one more call after the cut


# A5 ---------------------------------------------------------------------------


def test_a5_writer_runs_on_every_driver_finish() -> None:
    rig = Rig().start(
        [look(), fin_light(), fin_light(), fin_light()],
        writer=[fin_bad(), fin_light(), fin_light()],
    )
    result = rig.run()
    assert result.status == "answer"
    assert result.text == TEXT_LIGHT
    assert rig.writer is not None
    assert len(rig.writer.calls) == 2
    assert all(c.tool_choice == FORCED for c in rig.writer.calls)


# A6 ---------------------------------------------------------------------------


def _walk(node: Any) -> list[Any]:
    out = [node]
    if isinstance(node, dict):
        for v in node.values():
            out += _walk(v)
    elif isinstance(node, list):
        for v in node:
            out += _walk(v)
    return out


def test_a6_compact_keeps_empty_lists_and_drops_none() -> None:
    ctx = make_ctx()
    env = call(
        ctx,
        "lookup_violation",
        {"behaviors": ["đèn tín hiệu giao thông", "zzz"], "as_of": "2025-06-01"},
    )
    out = agent_loop.compact(env)
    data = json.loads(out) if isinstance(out, str) else out
    nodes = _walk(data)
    assert any(isinstance(n, dict) and n.get("candidates") == [] for n in nodes)
    for n in nodes:
        if isinstance(n, dict):
            assert None not in n.values()


# A7 ---------------------------------------------------------------------------


def test_a7_missing_usage_still_counts_toward_the_token_budget() -> None:
    script = [
        reply(
            tcall("search_provisions", {"query": f"q{n}", "as_of": "2025-06-01"}),
            pt=0,
            ct=0,
        )
        for n in range(10)
    ]
    rig = Rig().start(script, budget=Budget(tokens=2000))
    result = rig.run()
    assert result.status == "fallback"
    assert result.fallback_reason == "tokens"
    assert result.tool_steps < 8


# A8 ---------------------------------------------------------------------------


def test_a8_a_failing_fallback_is_traced_before_it_propagates() -> None:
    rig = Rig()

    def boom(question: str, current: Any, as_of: Any) -> Any:
        raise RuntimeError("fast path down")

    rig.start([bad_request()])
    agent = Agent(rig.ctx, rig.driver, boom, clock=rig.clock, sleep=rig.sleep)
    events: list[Any] = []
    with pytest.raises(RuntimeError, match="fast path down"):
        agent.run(
            [{"role": "user", "content": QUESTION}], CURRENT, on_event=events.append
        )
    fallbacks = [s for s in events if s.kind == "fallback"]
    assert fallbacks
    assert fallbacks[-1].status == "error"


# A9 ---------------------------------------------------------------------------


def test_a9_retry_step_carries_the_error_message() -> None:
    rig = Rig().start([rate_limit(), look(), fin_light()])
    result = rig.run()
    (retry,) = [s for s in result.steps if s.kind == "llm" and s.status == "retry"]
    assert "slow down" in json.dumps(retry.args, ensure_ascii=False, default=str)


# A10 --------------------------------------------------------------------------


class Obs:
    def __init__(self, kw: dict[str, Any]) -> None:
        self.kw = kw
        self.children: list[Obs] = []

    def start_observation(self, **kw: Any) -> "Obs":
        child = Obs(kw)
        self.children.append(child)
        return child

    def end(self, **kw: Any) -> None:
        pass


class Lf:
    roots: ClassVar[list[Obs]] = []

    def __init__(self, **kw: Any) -> None:
        pass

    def start_observation(self, **kw: Any) -> Obs:
        root = Obs(kw)
        Lf.roots.append(root)
        return root


def test_a10_llm_children_carry_the_model_name(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    Lf.roots = []
    monkeypatch.setitem(sys.modules, "langfuse", types.SimpleNamespace(Langfuse=Lf))
    tracer = tracing.make_tracer(
        {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"}
    )
    result = Rig().start([look(), fin_light()]).run()
    tracer.record_agent(trace_id="t", question="Q?", result=result)
    (root,) = Lf.roots
    llm = [
        (c, s)
        for c, s in zip(root.children, result.steps, strict=True)
        if s.kind == "llm"
    ]
    assert llm
    for child, step in llm:
        assert child.kw["model"] == step.name


# A11-A13 (Azure smoke run, step 4f) ---------------------------------------------


def _seen_light() -> tuple[Any, Evidence]:
    ctx = make_ctx()
    ev = Evidence()
    ev.add("lookup_violation", call(ctx, "lookup_violation", LOOK_LIGHT))
    return ctx, ev


def _finish(citations: list[str]) -> FinishArgs:
    return FinishArgs(
        type="answer", text=TEXT_LIGHT, rows=[LIGHT_ID], citations=citations
    )


def test_a11_readable_citation_is_accepted_like_its_id() -> None:
    ctx, ev = _seen_light()
    by_id = check_finish(ctx, _finish([LIGHT_PID]), ev)
    by_text = check_finish(ctx, _finish([C_LIGHT]), ev)
    assert by_id.ok, by_id.problems
    assert by_text.ok, by_text.problems
    assert by_text.problems == by_id.problems


def test_a11_readable_citation_of_an_unseen_provision_is_rejected() -> None:
    ctx, ev = _seen_light()
    c_speed = f"điểm b khoản 3 Điều 6 Nghị định {D168}"
    assert not check_finish(ctx, _finish([C_LIGHT, c_speed]), ev).ok


def test_a11_text_that_parses_to_no_id_is_rejected_with_a_problem() -> None:
    ctx, ev = _seen_light()
    check = check_finish(ctx, _finish([LIGHT_PID, "xem quy định về đèn đỏ"]), ev)
    assert not check.ok
    assert check.problems


def test_a12_result_citations_are_normalized_ids_in_order_without_duplicates() -> None:
    c_speed = f"điểm b khoản 3 Điều 6 Nghị định {D168}"
    rig = Rig().start(
        [
            reply(
                tcall("lookup_violation", LOOK_LIGHT),
                tcall("lookup_violation", {**LOOK_LIGHT, "behaviors": ["quá tốc độ"]}),
            ),
            fin(
                TEXT_TOTAL,
                [LIGHT_ID, SPEED_ID],
                [c_speed, LIGHT_PID, c_speed, C_LIGHT],
            ),
        ]
    )
    result = rig.run()
    assert result.status == "answer"
    assert result.citations == [SPEED_PID, LIGHT_PID]


@pytest.mark.parametrize("strict", [True, False])
def test_a13_finish_rows_and_citations_have_descriptions(strict: bool) -> None:
    (finish_tool,) = [
        t for t in agent_tools(strict=strict) if t["function"]["name"] == "finish"
    ]
    props = finish_tool["function"]["parameters"]["properties"]
    for name in ("rows", "citations"):
        assert isinstance(props[name].get("description"), str), name
        assert props[name]["description"].strip(), name
