"""The finish guard of the M9a step 4 agent loop.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 4 detail" (Design: "Guard and
verify on `finish`", Interface: `check_finish`, `Evidence`) and
docs/product/agent.md 17.3 ("an unreferenced number is rejected"). Envelopes
come from the tools' real `call()` over the fake records of agent_support.
"""

from datetime import date
from typing import Any

from agent_support import (
    C_LIGHT,
    LIGHT_ID,
    LIGHT_PID,
    LOOK_LIGHT,
    LOOK_OLD,
    LOOK_SPEED,
    OLD_ID,
    OLD_PID,
    PID_B,
    SPEED_ID,
    SPEED_PID,
    TEXT_LIGHT,
    TEXT_LIGHT_BAD,
    TEXT_REFUSAL,
    TEXT_REFUSAL_BAD,
    TEXT_TOTAL,
    TEXT_TWO_PERIODS,
    TEXT_TWO_PERIODS_SUM,
    make_ctx,
)

from luatgt.agent.guard import Evidence, check_finish
from luatgt.agent.tools import FinishArgs, ToolContext, call
from luatgt.ingest.index import Chunk

D168 = "168/2024/NĐ-CP"


def seen_from(ctx: ToolContext, *calls: tuple[str, dict[str, Any]]) -> Evidence:
    ev = Evidence()
    for name, args in calls:
        ev.add(name, call(ctx, name, args))
    return ev


def finish(
    text: str, rows: list[str], citations: list[str], type: str = "answer"
) -> FinishArgs:
    return FinishArgs(type=type, text=text, rows=rows, citations=citations)  # type: ignore[arg-type]


def lookups(ctx: ToolContext) -> Evidence:
    return seen_from(
        ctx,
        ("lookup_violation", LOOK_LIGHT),
        ("lookup_violation", LOOK_SPEED),
        ("lookup_violation", LOOK_OLD),
    )


def test_backed_answer_passes() -> None:
    ctx = make_ctx()
    ev = seen_from(ctx, ("lookup_violation", LOOK_LIGHT))
    check = check_finish(ctx, finish(TEXT_LIGHT, [LIGHT_ID], [LIGHT_PID]), ev)
    assert check.ok, check.problems


def test_row_never_returned_by_a_lookup_is_rejected() -> None:
    ctx = make_ctx()
    ev = seen_from(ctx, ("lookup_violation", LOOK_LIGHT))
    check = check_finish(ctx, finish(TEXT_LIGHT, [SPEED_ID], [LIGHT_PID]), ev)
    assert not check.ok
    assert check.problems


def test_invented_row_is_rejected() -> None:
    ctx = make_ctx()
    ev = seen_from(ctx, ("lookup_violation", LOOK_LIGHT))
    bad = finish(TEXT_LIGHT, ["viol:made-up@2025-01-01:car"], [LIGHT_PID])
    assert not check_finish(ctx, bad, ev).ok


def test_row_id_seen_only_in_a_total_is_not_a_lookup_result() -> None:
    ctx = make_ctx()
    total = ("compute_total_fine", {"result_ids": [LIGHT_ID], "as_of": "2025-06-01"})
    ev = seen_from(ctx, total)
    assert not check_finish(ctx, finish(TEXT_LIGHT, [LIGHT_ID], [LIGHT_PID]), ev).ok


def test_citation_never_seen_is_rejected() -> None:
    ctx = make_ctx()
    ev = seen_from(ctx, ("lookup_violation", LOOK_LIGHT))
    bad = finish(TEXT_LIGHT, [LIGHT_ID], [LIGHT_PID, SPEED_PID])
    assert not check_finish(ctx, bad, ev).ok


def test_citation_outside_the_corpus_is_rejected() -> None:
    ctx = make_ctx()
    ev = seen_from(ctx, ("lookup_violation", LOOK_LIGHT))
    bad = finish(TEXT_LIGHT, [LIGHT_ID], [LIGHT_PID, f"{D168}#D99.K9.z"])
    assert not check_finish(ctx, bad, ev).ok


def test_citation_seen_in_a_search_result_passes() -> None:
    ctx = make_ctx()
    ev = seen_from(
        ctx, ("search_provisions", {"query": "đèn tín hiệu", "as_of": "2025-06-01"})
    )
    text = f"Quy định nằm tại {C_LIGHT}."
    check = check_finish(ctx, finish(text, [], [LIGHT_PID]), ev)
    assert check.ok, check.problems


def test_citation_seen_only_in_result_data_passes() -> None:
    def search(
        query: str, period: Any, vehicle: str | None, limit: int
    ) -> list[tuple[Chunk, float]]:
        chunk = Chunk(
            id=LIGHT_PID,
            text="Quy định về đèn tín hiệu.",
            document_id=D168,
            provision_ids=(LIGHT_PID, PID_B),  # PID_B is not in the provenance
            valid_from=date(2025, 1, 1),
            valid_to=None,
        )
        return [(chunk, 0.9)]

    ctx = make_ctx(search=search)
    ev = seen_from(
        ctx, ("search_provisions", {"query": "đèn tín hiệu", "as_of": "2025-06-01"})
    )
    text = f"Quy định nằm tại điểm c khoản 3 Điều 6 Nghị định {D168}."
    check = check_finish(ctx, finish(text, [], [PID_B]), ev)
    assert check.ok, check.problems


def test_amount_not_backed_by_the_rows_is_rejected() -> None:
    ctx = make_ctx()
    ev = lookups(ctx)
    check = check_finish(ctx, finish(TEXT_LIGHT_BAD, [LIGHT_ID], [LIGHT_PID]), ev)
    assert not check.ok


def test_amount_of_a_row_not_in_the_finish_is_rejected() -> None:
    ctx = make_ctx()
    ev = lookups(ctx)
    text = f"Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng theo {C_LIGHT}."
    assert not check_finish(ctx, finish(text, [LIGHT_ID], [LIGHT_PID]), ev).ok


def test_computed_total_of_rows_in_one_period_passes() -> None:
    ctx = make_ctx()
    ev = lookups(ctx)
    args = finish(TEXT_TOTAL, [LIGHT_ID, SPEED_ID], [LIGHT_PID, SPEED_PID])
    check = check_finish(ctx, args, ev)
    assert check.ok, check.problems


def test_total_without_its_rows_is_rejected() -> None:
    ctx = make_ctx()
    ev = lookups(ctx)
    assert not check_finish(ctx, finish(TEXT_TOTAL, [LIGHT_ID], [LIGHT_PID]), ev).ok


def test_rows_from_two_periods_are_each_checked_at_their_own_date() -> None:
    ctx = make_ctx()
    ev = lookups(ctx)
    args = finish(TEXT_TWO_PERIODS, [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID])
    check = check_finish(ctx, args, ev)
    assert check.ok, check.problems


def test_no_total_across_two_periods() -> None:
    ctx = make_ctx()
    ev = lookups(ctx)
    args = finish(TEXT_TWO_PERIODS_SUM, [OLD_ID, LIGHT_ID], [OLD_PID, LIGHT_PID])
    assert not check_finish(ctx, args, ev).ok


def test_refusal_without_amounts_passes() -> None:
    ctx = make_ctx()
    check = check_finish(ctx, finish(TEXT_REFUSAL, [], [], "refusal"), Evidence())
    assert check.ok, check.problems


def test_amount_in_a_refusal_is_rejected() -> None:
    ctx = make_ctx()
    args = finish(TEXT_REFUSAL_BAD, [], [], "refusal")
    assert not check_finish(ctx, args, Evidence()).ok


def test_answer_with_no_citation_is_rejected() -> None:
    ctx = make_ctx()
    ev = seen_from(ctx, ("lookup_violation", LOOK_LIGHT))
    args = finish("Bị phạt tiền, mức cụ thể tùy hành vi.", [LIGHT_ID], [])
    assert not check_finish(ctx, args, ev).ok


def test_evidence_starts_empty_so_any_row_is_rejected() -> None:
    ctx = make_ctx()
    args = finish(TEXT_LIGHT, [LIGHT_ID], [LIGHT_PID])
    assert not check_finish(ctx, args, Evidence()).ok
