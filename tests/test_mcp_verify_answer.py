"""M9a step 3 acceptance: verify_answer and the PUBLIC_TOOLS registry.

Source: docs/plans/active/m9a-agent-mcp.md "Step 3 detail" (Interface,
`luatgt.agent.tools`) and docs/product/agent.md 17.5.
"""

from typing import Any

import pytest
from mcp_support import (
    ANSWER_OK,
    ANSWER_WRONG_AMOUNT,
    AS_OF,
    BEFORE_ANY_VERSION,
    CAR_LIGHT,
    D168,
    LIGHT_ID,
    LIGHT_PID,
    SPEED_ID,
    UNKNOWN_PID,
    UNKNOWN_RESULT_ID,
    make_context,
)

from luatgt.agent.tools import PUBLIC_TOOLS, TOOLS, ToolContext, call

PUBLIC_NAMES = {
    "resolve_date",
    "search_provisions",
    "lookup_violation",
    "compare_periods",
    "get_provision",
    "compute_total_fine",
    "verify_answer",
}


def verify(ctx: ToolContext, **args: Any) -> Any:
    base = {"answer": ANSWER_OK, "as_of": AS_OF}
    return call(ctx, "verify_answer", {**base, **args}, tools=PUBLIC_TOOLS)


# --- registries ---------------------------------------------------------------


def test_public_tools_are_the_seven_without_finish() -> None:
    # Interface: PUBLIC_TOOLS = the MCP registry, no `finish`.
    assert set(PUBLIC_TOOLS) == PUBLIC_NAMES


def test_agent_tools_registry_is_unchanged() -> None:
    # Interface: `TOOLS` (the agent's seven) is unchanged.
    assert set(TOOLS) == {
        "resolve_date",
        "search_provisions",
        "lookup_violation",
        "compare_periods",
        "get_provision",
        "compute_total_fine",
        "finish",
    }
    assert "verify_answer" not in TOOLS


def test_call_takes_the_registry_as_a_parameter() -> None:
    # Interface: call(ctx, name, args, tools=TOOLS).
    ctx = make_context()
    assert call(ctx, "finish", {"type": "refusal", "text": "x"}).status == "ok"
    refused = call(ctx, "finish", {"type": "refusal", "text": "x"}, tools=PUBLIC_TOOLS)
    assert refused.status == "error"
    assert refused.hint
    assert "resolve_date" in refused.hint
    default = call(ctx, "verify_answer", {"answer": "x", "as_of": AS_OF})
    assert default.status == "error"


def test_context_corpus_ids_defaults_to_empty() -> None:
    # Interface: ToolContext.corpus_ids: Collection[str] (default empty).
    ctx = make_context()
    bare = ToolContext(
        records=ctx.records,
        history=ctx.history,
        earliest=ctx.earliest,
        current=ctx.current,
        match=ctx.match,
        search=ctx.search,
    )
    assert len(bare.corpus_ids) == 0


# --- verify_answer: results ---------------------------------------------------


def test_verify_correct_answer_with_resolved_ids_is_ok() -> None:
    # Interface: a correct answer with resolved ids -> data.ok true.
    env = verify(make_context(), result_ids=[LIGHT_ID], provision_ids=[LIGHT_PID])
    assert env.status == "ok"
    assert env.data["ok"] is True
    assert env.data["problems"] == []
    assert env.data["unresolved"] == []
    assert isinstance(env.data["citations"], list)


def test_verify_data_has_the_contract_keys() -> None:
    env = verify(make_context(), result_ids=[LIGHT_ID], provision_ids=[LIGHT_PID])
    assert {"ok", "problems", "citations", "unresolved"} <= set(env.data)


def test_verify_provenance_lists_the_resolved_records() -> None:
    # Interface: provenance = the resolved records and provisions.
    env = verify(make_context(), result_ids=[LIGHT_ID], provision_ids=[LIGHT_PID])
    assert LIGHT_PID in {p.provision_id for p in env.provenance}
    assert all(p.valid_from for p in env.provenance)


def test_verify_amount_not_in_cited_records_is_not_ok() -> None:
    # Interface: an amount not in the cited records -> ok false with a problem.
    env = verify(
        make_context(),
        answer=ANSWER_WRONG_AMOUNT,
        result_ids=[LIGHT_ID],
        provision_ids=[LIGHT_PID],
    )
    assert env.status == "ok"  # a failed check is a result, not a tool error
    assert env.data["ok"] is False
    assert env.data["problems"]
    assert any(
        "5000000" in p.replace(".", "").replace(",", "") for p in env.data["problems"]
    )


def test_verify_citation_exists_through_history_without_corpus_ids() -> None:
    # Interface: a citation exists when in ctx.corpus_ids or ctx.history(id)
    # is not None.
    ctx = make_context(corpus_ids=())
    env = verify(ctx, result_ids=[LIGHT_ID], provision_ids=[LIGHT_PID])
    assert env.data["ok"] is True


def test_verify_citation_unknown_everywhere_is_not_ok() -> None:
    # Same rule, other side: not in corpus_ids and history is None.
    ctx = make_context(corpus_ids=())
    answer = f"Phạt tiền theo điểm a khoản 1 Điều 99 Nghị định {D168}."
    env = verify(ctx, answer=answer, provision_ids=[LIGHT_PID])
    assert env.data["ok"] is False
    assert env.data["problems"]


def test_verify_unknown_result_id_is_unresolved() -> None:
    # Interface: an id that does not resolve is in `unresolved`, named in a
    # problem, and makes ok false.
    env = verify(
        make_context(),
        result_ids=[LIGHT_ID, UNKNOWN_RESULT_ID],
        provision_ids=[LIGHT_PID],
    )
    assert env.status == "ok"
    assert UNKNOWN_RESULT_ID in env.data["unresolved"]
    assert LIGHT_ID not in env.data["unresolved"]
    assert env.data["ok"] is False
    assert any(UNKNOWN_RESULT_ID in p for p in env.data["problems"])


def test_verify_unknown_provision_id_is_unresolved() -> None:
    env = verify(make_context(), result_ids=[LIGHT_ID], provision_ids=[UNKNOWN_PID])
    assert UNKNOWN_PID in env.data["unresolved"]
    assert env.data["ok"] is False
    assert any(UNKNOWN_PID in p for p in env.data["problems"])


def test_verify_result_id_with_no_record_at_as_of_is_unresolved() -> None:
    # Interface: a resolved result_id gives its record, valid at as_of; no
    # record at as_of -> unresolved.
    env = verify(make_context(), as_of=BEFORE_ANY_VERSION, result_ids=[LIGHT_ID])
    assert LIGHT_ID in env.data["unresolved"]
    assert env.data["ok"] is False


def test_verify_provision_with_no_version_at_as_of_is_unresolved() -> None:
    env = verify(make_context(), as_of=BEFORE_ANY_VERSION, provision_ids=[LIGHT_PID])
    assert LIGHT_PID in env.data["unresolved"]
    assert env.data["ok"] is False


def test_verify_without_ids_a_citing_answer_is_not_ok() -> None:
    # Interface: no ids -> nothing in context -> an answer that cites things
    # is not ok.
    env = verify(make_context())
    assert env.status == "ok"
    assert env.data["ok"] is False
    assert env.data["problems"]


def test_verify_never_guesses_a_record_from_a_near_id() -> None:
    # agent.md 17.5: an id that does not resolve is reported, never guessed.
    near = LIGHT_ID.replace(":car", ":motorbike")
    env = verify(make_context(), result_ids=[near], provision_ids=[LIGHT_PID])
    assert near in env.data["unresolved"]
    assert env.data["ok"] is False


def test_verify_is_stateless_between_calls() -> None:
    # Stateless like result_id: a second call with no ids does not see the
    # ids of the first.
    ctx = make_context()
    assert verify(ctx, result_ids=[LIGHT_ID], provision_ids=[LIGHT_PID]).data["ok"]
    assert verify(ctx).data["ok"] is False


def test_verify_resolves_each_ids_independently() -> None:
    # A second real record is a resolved id, not an unresolved one.
    env = verify(make_context(), result_ids=[LIGHT_ID, SPEED_ID], provision_ids=[])
    assert env.data["unresolved"] == []


# --- verify_answer: bounded arguments -----------------------------------------


@pytest.mark.parametrize(
    ("args", "field"),
    [
        ({"answer": "x" * 4001}, "answer"),
        ({"answer": ""}, "answer"),
        ({"result_ids": [LIGHT_ID] * 11}, "result_ids"),
        ({"provision_ids": [LIGHT_PID] * 21}, "provision_ids"),
        ({"color": "red"}, "color"),
        ({"result_ids": "not-a-list"}, "result_ids"),
        ({"as_of": "not-a-date"}, "as_of"),
    ],
)
def test_verify_rejects_bad_arguments_with_a_hint(
    args: dict[str, Any], field: str
) -> None:
    # Interface: VerifyAnswerArgs bounds, extra fields forbidden.
    env = verify(make_context(), **args)
    assert env.status == "error"
    assert env.hint
    assert field in env.hint


def test_verify_accepts_the_upper_bounds() -> None:
    ids = [f"viol:{D168}#D6.K{i}.a@2025-01-01:car" for i in range(10)]
    pids = [f"{D168}#D99.K{i}.a" for i in range(20)]
    env = verify(make_context(), answer="x" * 4000, result_ids=ids, provision_ids=pids)
    assert env.status == "ok"
    assert env.data["ok"] is False


def test_verify_result_ids_resolve_from_the_record_alone() -> None:
    # Sanity on the fixture: the id the tests use is the one lookup returns.
    env = call(
        make_context(),
        "lookup_violation",
        {"behaviors": [CAR_LIGHT.behavior_text], "as_of": AS_OF},
        tools=PUBLIC_TOOLS,
    )
    ids = [c["result_id"] for c in env.data["results"][0]["candidates"]]
    assert LIGHT_ID in ids
