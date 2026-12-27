"""M9a step 6c-cp acceptance: the `compare_periods` agent/MCP tool.

Source: docs/plans/completed/m9a-agent-mcp.md step "6c-cp" (the bullet list) and
docs/product/agent.md 17.3 (the `compare_periods` row and the rule "Cross-period
questions use `compare_periods`"). Everything runs in memory over fake records
and a deterministic fake `match`; no network, no models.
"""

from collections.abc import Sequence
from datetime import date
from typing import Any

import pytest
from agent_support import (
    C_LIGHT,
    C_OLD,
    LIGHT_ID,
    LIGHT_PID,
    OLD_ID,
    OLD_PID,
    SPEED_ID,
    TEXT_TWO_PERIODS,
    make_ctx,
    rid,
    violation,
)
from mcp import Client

from luatgt.agent.envelope import Envelope
from luatgt.agent.guard import Evidence, check_finish
from luatgt.agent.tools import (
    PUBLIC_TOOLS,
    TOOLS,
    ComparePeriodsArgs,
    FinishArgs,
    LookupViolationArgs,
    ToolContext,
    call,
    compare_periods,
    lookup_violation,
)
from luatgt.ingest.extract import Violation
from luatgt.mcp.server import build_server

D = "168/2024/NĐ-CP"
EARLIEST = date(2013, 7, 1)
CURRENT = date(2026, 6, 1)
BEHAVIOR = "đèn đỏ"

# car records: A 2020..2025, B 2025.., N (vehicle None) 2023..2024; M is a
# motorbike record that must not leak into a car query.
A = violation(
    f"{D}#A", behavior_text="đèn đỏ a", valid_from=date(2020, 1, 1),
    valid_to=date(2025, 1, 1),
)  # fmt: skip
B = violation(f"{D}#B", behavior_text="đèn đỏ b", valid_from=date(2025, 1, 1))
N = violation(
    f"{D}#N", behavior_text="đèn đỏ n", vehicle_type=None,
    valid_from=date(2023, 1, 1), valid_to=date(2024, 1, 1),
)  # fmt: skip
M = violation(
    f"{D}#M", behavior_text="đèn đỏ m", vehicle_type="motorbike",
    valid_from=date(2022, 6, 1), valid_to=date(2025, 1, 1),
)  # fmt: skip
RECORDS = (A, B, N, M)


class FakeMatch:
    """Records whose behavior_text contains the behavior, by provision id."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, list[str], int]] = []

    def __call__(
        self, text: str, records: Sequence[Violation], limit: int
    ) -> list[tuple[Violation, float]]:
        self.calls.append((text, sorted(rid(r) for r in records), limit))
        hits = sorted((r for r in records if text in r.behavior_text),
                      key=lambda r: r.provision_id)  # fmt: skip
        return [(r, 0.5) for r in hits][:limit]


def ctx_for(
    records: Sequence[Violation] = RECORDS, match: FakeMatch | None = None
) -> ToolContext:
    base = make_ctx()
    return ToolContext(
        records=records,
        history=base.history,
        earliest=EARLIEST,
        current=CURRENT,
        match=match or FakeMatch(),
        search=base.search,
        source_urls=base.source_urls,
        corpus_ids={r.provision_id for r in records},
    )


def run(args: dict[str, Any], ctx: ToolContext | None = None) -> Envelope:
    return call(
        ctx or ctx_for(), "compare_periods", {"behavior": BEHAVIOR, **args},
        tools=PUBLIC_TOOLS,
    )  # fmt: skip


def spans(env: Envelope) -> list[tuple[str, str, str, list[str]]]:
    return [
        (
            p["from"],
            p["to"],
            p["status"],
            [c["provision_id"].partition("#")[2] for c in p["candidates"]],
        )
        for p in env.data["results"]
    ]


# --- args validation (6c-cp bullet 1) -----------------------------------------


def test_args_defaults_and_extra_field_forbidden() -> None:
    # 6c-cp: ComparePeriodsArgs(behavior, vehicle_type=None, date_from=None,
    # date_to=None, limit=3), extra forbidden. v8: limit default 2, scope "all".
    args = ComparePeriodsArgs(behavior="x")
    assert (
        args.vehicle_type,
        args.date_from,
        args.date_to,
        args.limit,
        args.scope,
    ) == (None, None, None, 2, "all")
    env = run({"unknown": 1})
    assert env.status == "error" and env.hint


@pytest.mark.parametrize("limit", [0, 6, -1])
def test_limit_outside_1_to_5_is_an_error(limit: int) -> None:
    # 6c-cp: limit: int = Field(3, ge=1, le=5).
    assert run({"limit": limit}).status == "error"


@pytest.mark.parametrize("limit", [1, 5])
def test_limit_bounds_are_accepted(limit: int) -> None:
    # 6c-cp: limit ge=1, le=5 (inclusive bounds).
    assert run({"limit": limit}).status == "ok"


def test_date_from_after_date_to_is_an_error_envelope() -> None:
    # 6c-cp: `date_from > date_to` -> validation error (error envelope via call).
    env = run({"date_from": "2024-01-02", "date_to": "2024-01-01"})
    assert env.status == "error" and env.hint


def test_bad_behavior_or_vehicle_is_an_error() -> None:
    # 6c-cp: behavior: Behavior (1..500 chars), vehicle_type: VehicleType | None.
    assert (
        call(ctx_for(), "compare_periods", {"behavior": ""}, PUBLIC_TOOLS).status
        == "error"
    )
    assert (
        call(ctx_for(), "compare_periods", {"behavior": "x" * 501}, PUBLIC_TOOLS).status
        == "error"
    )
    assert run({"vehicle_type": "plane"}).status == "error"
    assert call(ctx_for(), "compare_periods", {}, PUBLIC_TOOLS).status == "error"


# --- window and boundaries -----------------------------------------------------


def test_default_window_is_earliest_to_current() -> None:
    # 6c-cp: lo = date_from or ctx.earliest, hi = date_to or ctx.current.
    env = run({"vehicle_type": "car"})
    rows = spans(env)
    assert rows[0][0] == EARLIEST.isoformat()
    assert rows[-1][1] == CURRENT.isoformat()


def test_boundaries_periods_and_vehicle_filter() -> None:
    # 6c-cp: boundaries = lo + every valid_from/valid_to of the vehicle-filtered
    # records in (lo, hi], sorted; period i ends the day before boundary i+1,
    # the last at hi; a vehicle filter keeps records whose vehicle_type is the
    # asked one or None (so M, a motorbike record, adds no boundary for a car).
    env = run({"vehicle_type": "car", "limit": 5})
    assert env.status == "ok"
    assert spans(env) == [
        ("2013-07-01", "2019-12-31", "not_found", []),
        ("2020-01-01", "2022-12-31", "ok", ["A"]),
        ("2023-01-01", "2023-12-31", "ok", ["A", "N"]),
        ("2024-01-01", "2024-12-31", "ok", ["A"]),
        ("2025-01-01", "2026-06-01", "ok", ["B"]),
    ]


def test_vehicle_filter_keeps_records_without_vehicle_type() -> None:
    # 6c-cp: pool keeps vehicle_type None records (as lookup_violation).
    env = run({"vehicle_type": "motorbike", "limit": 5})
    flat = [name for _, _, _, names in spans(env) for name in names]
    assert "N" in flat and "M" in flat
    assert "A" not in flat and "B" not in flat


def test_no_vehicle_filter_pools_every_vehicle_type() -> None:
    # 6c-cp: vehicle_type None keeps every record (US-01 AC2 as lookup_violation).
    env = run({"limit": 5})
    flat = {name for _, _, _, names in spans(env) for name in names}
    assert flat == {"A", "B", "N", "M"}
    assert ("2022-06-01", "2022-12-31", "ok", ["A", "M"]) in spans(env)


def test_match_gets_the_pool_valid_at_each_period_start() -> None:
    # 6c-cp: per period ctx.match(behavior, pool(start), limit); pool = records
    # valid at start (valid_from <= d < valid_to), vehicle-filtered.
    fake = FakeMatch()
    run({"vehicle_type": "car", "limit": 2}, ctx_for(match=fake))
    seen = {(text, tuple(ids), limit) for text, ids, limit in fake.calls if ids}
    assert seen == {
        (BEHAVIOR, (rid(A),), 2),
        (BEHAVIOR, (rid(A), rid(N)), 2),
        (BEHAVIOR, (rid(B),), 2),
    }


def test_explicit_window_clips_first_and_last_period() -> None:
    # 6c-cp: lo = date_from, hi = date_to; only boundaries in (lo, hi] count.
    env = run(
        {
            "vehicle_type": "car",
            "limit": 5,
            "date_from": "2021-01-01",
            "date_to": "2023-06-30",
        }
    )
    assert spans(env) == [
        ("2021-01-01", "2022-12-31", "ok", ["A"]),
        ("2023-01-01", "2023-06-30", "ok", ["A", "N"]),
    ]


def test_boundary_equal_to_hi_makes_a_one_day_last_period() -> None:
    # 6c-cp: boundaries use lo < b <= hi, so b == hi is included.
    env = run(
        {
            "vehicle_type": "car",
            "limit": 5,
            "date_from": "2024-06-01",
            "date_to": "2025-01-01",
        }
    )
    assert spans(env) == [
        ("2024-06-01", "2024-12-31", "ok", ["A"]),
        ("2025-01-01", "2025-01-01", "ok", ["B"]),
    ]


def test_boundary_equal_to_lo_adds_no_extra_period() -> None:
    # 6c-cp: lo < b, so a boundary on lo itself is not a new boundary.
    env = run(
        {
            "vehicle_type": "car",
            "limit": 5,
            "date_from": "2025-01-01",
            "date_to": "2025-03-01",
        }
    )
    assert spans(env) == [("2025-01-01", "2025-03-01", "ok", ["B"])]


@pytest.mark.parametrize(
    "window",
    [
        {"date_from": "2005-01-01", "date_to": "2013-06-30"},  # before earliest
        {"date_from": "2026-06-02", "date_to": "2027-01-01"},  # after current
        {"date_to": "2013-06-30"},  # open start, ends before earliest
        {"date_from": "2026-06-02"},  # open end, starts after current
    ],
)
def test_window_wholly_outside_corpus_range_is_not_found(
    window: dict[str, str],
) -> None:
    # 6c-cp: a window wholly outside [ctx.earliest, ctx.current] -> not_found
    # with a hint.
    env = run({"vehicle_type": "car", **window})
    assert env.status == "not_found" and env.hint


# --- merge, order, candidates --------------------------------------------------


def test_adjacent_periods_with_same_candidates_merge() -> None:
    # 6c-cp: adjacent periods with the same candidate result_id list (same
    # order) merge into one; `to` takes the later end. Here X (2023..2024) does
    # not match the behavior, so its boundaries leave A's candidates unchanged.
    x = violation(
        f"{D}#X", behavior_text="tốc độ", valid_from=date(2023, 1, 1),
        valid_to=date(2024, 1, 1),
    )  # fmt: skip
    env = run({"vehicle_type": "car"}, ctx_for((A, B, x)))
    assert spans(env) == [
        ("2013-07-01", "2019-12-31", "not_found", []),
        ("2020-01-01", "2024-12-31", "ok", ["A"]),
        ("2025-01-01", "2026-06-01", "ok", ["B"]),
    ]


def test_same_candidates_in_different_order_do_not_merge() -> None:
    # 6c-cp: merge needs "the same order"; a different order is a new period.
    p = violation(f"{D}#P", behavior_text="đèn đỏ", valid_from=date(2020, 1, 1))
    q = violation(f"{D}#Q", behavior_text="đèn đỏ", valid_from=date(2020, 1, 1))
    # matches nothing; only adds a boundary at 2023-01-01
    r = violation(f"{D}#R", behavior_text="khác", valid_from=date(2023, 1, 1))

    def reversed_after_2023(
        text: str, records: Sequence[Violation], limit: int
    ) -> list[tuple[Violation, float]]:
        late = any(x.valid_from.year >= 2023 for x in records)
        hits = sorted((x for x in records if text in x.behavior_text),
                      key=lambda x: x.provision_id, reverse=late)  # fmt: skip
        return [(x, 0.5) for x in hits][:limit]

    ctx = ctx_for((p, q, r), match=None)
    ctx = ToolContext(**{**ctx.__dict__, "match": reversed_after_2023})
    env = run({"vehicle_type": "car", "limit": 5, "date_from": "2020-01-01"}, ctx)
    got = spans(env)
    assert len(got) == 2
    assert got[0][3] == ["P", "Q"] and got[1][3] == ["Q", "P"]


def test_results_are_oldest_first() -> None:
    # 6c-cp: Data results oldest first.
    env = run({"vehicle_type": "car", "limit": 5})
    starts = [p["from"] for p in env.data["results"]]
    assert starts == sorted(starts) and len(starts) == len(set(starts))
    for p in env.data["results"]:
        assert p["from"] <= p["to"]


def test_data_shape_and_candidates_match_lookup_violation() -> None:
    # 6c-cp: data = {"behavior": str, "results": [{from, to, status,
    # candidates: [concise candidate as lookup_violation's]}]}.
    ctx = ctx_for()
    env = run({"vehicle_type": "car", "limit": 5}, ctx)
    assert env.data["behavior"] == BEHAVIOR
    for p in env.data["results"]:
        assert set(p) == {"from", "to", "status", "candidates"}
        assert p["status"] == ("ok" if p["candidates"] else "not_found")
    last = env.data["results"][-1]["candidates"]
    ref = call(
        ctx,
        "lookup_violation",
        {"behaviors": [BEHAVIOR], "as_of": "2025-06-01", "vehicle_type": "car",
         "limit": 5},
    )  # fmt: skip
    # v8: compare_periods candidates = lookup_violation's + `period_text`.
    assert [{k: v for k, v in c.items() if k != "period_text"} for c in last] == (
        ref.data["results"][0]["candidates"]
    )
    assert set(last[0]) == {"period_text"} | set(
        lookup_violation(
            ctx,
            LookupViolationArgs(behaviors=[BEHAVIOR], as_of=date(2025, 6, 1)),
        ).data["results"][0]["candidates"][0]
    )


def test_limit_caps_candidates_per_period() -> None:
    # 6c-cp: each period asks ctx.match(..., limit).
    env = run({"vehicle_type": "car", "limit": 1})
    assert all(len(p["candidates"]) <= 1 for p in env.data["results"])
    # with limit 1 the 2023 period's list is [A], as its neighbours': merged
    assert ("2020-01-01", "2024-12-31", "ok", ["A"]) in spans(env)


def test_provenance_lists_each_distinct_record_once() -> None:
    # 6c-cp: provenance: each distinct record once (A is in three periods).
    env = run({"vehicle_type": "car", "limit": 5})
    keys = [(p.provision_id, p.valid_from) for p in env.provenance]
    assert len(keys) == len(set(keys))
    assert {k[0].partition("#")[2] for k in keys} == {"A", "B", "N"}
    assert (A.provision_id, A.valid_from) in keys


def test_no_candidate_anywhere_is_not_found_with_data_kept() -> None:
    # 6c-cp: no candidate in any period -> not_found (data kept).
    env = run({"behavior": "không có hành vi này", "vehicle_type": "car"})
    assert env.status == "not_found" and env.hint
    assert env.data["behavior"] == "không có hành vi này"
    assert env.data["results"]
    assert all(
        p["status"] == "not_found" and p["candidates"] == []
        for p in env.data["results"]
    )


def test_result_id_is_prefixed_and_stable() -> None:
    # 6c-cp: result_id = _call_id("compare_periods", args) -> "compare_periods:<hash>".
    first = run({"vehicle_type": "car"})
    again = run({"vehicle_type": "car"})
    other = run({"vehicle_type": "motorbike"})
    assert first.result_id is not None
    assert first.result_id.startswith("compare_periods:")
    assert first.result_id == again.result_id != other.result_id
    direct = compare_periods(
        ctx_for(), ComparePeriodsArgs(behavior=BEHAVIOR, vehicle_type="car")
    )
    assert direct.result_id == first.result_id


# --- registry and MCP ----------------------------------------------------------


def test_registered_in_tools_and_public_tools() -> None:
    # Q10 A: MCP only (PUBLIC_TOOLS); the agent's TOOLS stay as agent-v4's.
    assert "compare_periods" not in TOOLS
    assert PUBLIC_TOOLS["compare_periods"] == (ComparePeriodsArgs, compare_periods)
    assert compare_periods.__doc__


@pytest.mark.anyio
async def test_mcp_server_lists_it_with_an_input_schema() -> None:
    # 6c-cp: MCP lists it, schema and docstring as the others.
    async with Client(build_server(ctx_for())) as client:
        listed = await client.list_tools()
    tool = next(t for t in listed.tools if t.name == "compare_periods")
    assert tool.input_schema == ComparePeriodsArgs.model_json_schema()
    assert tool.description
    assert "behavior" in tool.input_schema["properties"]


@pytest.mark.anyio
async def test_mcp_server_runs_it() -> None:
    # 6c-cp: MCP exposes it as a working tool (same envelope as `call`).
    async with Client(build_server(ctx_for())) as client:
        res = await client.call_tool(
            "compare_periods", {"behavior": BEHAVIOR, "vehicle_type": "car"}
        )
    assert not res.is_error
    assert res.structured_content is not None
    assert res.structured_content["status"] == "ok"
    assert res.structured_content["result_id"].startswith("compare_periods:")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


# --- guard (real fixtures from agent_support) ----------------------------------

BEHAVIOR_REAL = "đèn tín hiệu giao thông"


def _real_evidence() -> tuple[ToolContext, Evidence]:
    ctx = make_ctx()
    env = call(
        ctx, "compare_periods", {"behavior": BEHAVIOR_REAL, "vehicle_type": "car"},
        PUBLIC_TOOLS,
    )  # fmt: skip
    assert env.status == "ok"
    seen = Evidence()
    seen.add("compare_periods", env)
    return ctx, seen


def test_evidence_takes_result_ids_from_compare_periods() -> None:
    # 6c-cp: Evidence.add takes result_ids from compare_periods as from
    # lookup_violation.
    _, seen = _real_evidence()
    assert {LIGHT_ID, OLD_ID} <= seen.result_ids
    assert SPEED_ID not in seen.result_ids
    assert {LIGHT_PID, OLD_PID} <= seen.provision_ids


def test_finish_with_rows_only_from_compare_periods_passes() -> None:
    # 6c-cp: a finish whose rows are result_ids returned only by compare_periods
    # passes the "returned by a tool" check.
    ctx, seen = _real_evidence()
    args = FinishArgs(
        type="answer",
        text=TEXT_TWO_PERIODS,
        rows=[OLD_ID, LIGHT_ID],
        citations=[OLD_PID, LIGHT_PID],
    )
    check = check_finish(ctx, args, seen)
    assert check.ok, check.problems
    assert C_OLD in TEXT_TWO_PERIODS and C_LIGHT in TEXT_TWO_PERIODS


def test_finish_with_a_never_returned_id_is_still_rejected() -> None:
    # 6c-cp: the guard's "not returned" problem names both tools; an id no tool
    # returned is rejected.
    ctx, seen = _real_evidence()
    args = FinishArgs(
        type="answer",
        text=TEXT_TWO_PERIODS,
        rows=[OLD_ID, LIGHT_ID, SPEED_ID],
        citations=[OLD_PID, LIGHT_PID],
    )
    check = check_finish(ctx, args, seen)
    assert not check.ok
    problem = next(p for p in check.problems if SPEED_ID in p)
    assert "lookup_violation" in problem


# --- review fixes (6c-cp review): cost bounds ---------------------------------


def test_unchanged_pool_is_not_matched_again() -> None:
    # match runs only when the pool changes: O leaving at 2023 changes it
    # (2 calls, same candidates, merged); a single record never does (1 call).
    p = violation(f"{D}#P", behavior_text="đèn đỏ", valid_from=date(2020, 1, 1))
    other = violation(
        f"{D}#O", behavior_text="khác", valid_from=date(2020, 1, 1),
        valid_to=date(2023, 1, 1),
    )  # fmt: skip
    match = FakeMatch()
    env = run({"vehicle_type": "car", "date_from": "2020-01-01"},
              ctx_for((p, other), match))  # fmt: skip
    # the pool changes at 2023 (O leaves): two calls; the result merges
    assert len(match.calls) == 2
    assert spans(env) == [("2020-01-01", "2026-06-01", "ok", ["P"])]
    match2 = FakeMatch()
    run({"vehicle_type": "car", "date_from": "2021-01-01"}, ctx_for((p,), match2))
    assert len(match2.calls) == 1


def test_more_than_max_periods_keeps_the_latest_and_says_truncated() -> None:
    from luatgt.agent.tools import MAX_PERIODS

    recs = [
        violation(
            f"{D}#Y{y}",
            behavior_text="đèn đỏ",
            valid_from=date(y, 1, 1),
            valid_to=date(y + 1, 1, 1),
        )
        for y in range(2010, 2026)
    ]
    env = run({"vehicle_type": "car"}, ctx_for(recs))
    periods = env.data["results"]
    assert len(periods) <= MAX_PERIODS
    assert env.data.get("truncated") is True
    assert periods[-1]["to"] == CURRENT.isoformat()


def test_few_periods_have_no_truncated_flag() -> None:
    env = run({"vehicle_type": "car"})
    assert "truncated" not in env.data


# --- v8 (plan step 6c-cp, "v8 (2026-12-24"): scope, limit 2, period_text -------


def _chain() -> tuple[Violation, ...]:
    # periods (car; FakeMatch sorts by id, W < X): 2020-21 [X]; 2022 [W, X]; 2023 [X, Z]; 2024.. [X]
    x = violation(f"{D}#X", behavior_text="đèn đỏ x", valid_from=date(2020, 1, 1))
    y = violation(
        f"{D}#W", behavior_text="đèn đỏ w", valid_from=date(2022, 1, 1),
        valid_to=date(2023, 1, 1),
    )  # fmt: skip
    z = violation(
        f"{D}#Z", behavior_text="đèn đỏ z", valid_from=date(2023, 1, 1),
        valid_to=date(2024, 1, 1),
    )  # fmt: skip
    return (x, y, z)


def test_v8_scope_default_all_and_invalid_scope_is_an_error() -> None:
    # v8: scope: Literal["all", "previous"] = "all"; `all` = every period.
    assert ComparePeriodsArgs(behavior="x").scope == "all"
    env = run({"vehicle_type": "car", "limit": 5, "scope": "all"})
    assert len(spans(env)) == 5
    assert spans(run({"vehicle_type": "car", "limit": 5})) == spans(env)
    bad = run({"scope": "latest"})
    assert bad.status == "error" and bad.hint


def test_v8_previous_returns_last_and_latest_earlier_differing_period() -> None:
    # v8: previous = the last period + the latest earlier period whose first
    # candidate differs from the last one's; oldest first.
    env = run({"vehicle_type": "car", "scope": "previous"})
    assert env.status == "ok"
    assert spans(env) == [
        ("2024-01-01", "2024-12-31", "ok", ["A"]),
        ("2025-01-01", "2026-06-01", "ok", ["B"]),
    ]


def test_v8_previous_skips_earlier_periods_with_the_same_first_candidate() -> None:
    # v8: earlier periods whose first candidate equals the last one's are
    # skipped (2023 [X, Z] and 2024 share first X with the last period).
    env = run({"vehicle_type": "car", "scope": "previous"}, ctx_for(_chain()))
    assert spans(env) == [
        ("2022-01-01", "2022-12-31", "ok", ["W", "X"]),
        ("2024-01-01", "2026-06-01", "ok", ["X"]),
    ]


def test_v8_previous_skips_not_found_periods() -> None:
    # v8: the earlier period must have status ok; a not_found gap is skipped.
    u = violation(
        f"{D}#U", behavior_text="đèn đỏ u", valid_from=date(2020, 1, 1),
        valid_to=date(2021, 1, 1),
    )  # fmt: skip
    v = violation(f"{D}#V", behavior_text="đèn đỏ v", valid_from=date(2024, 1, 1))
    env = run({"vehicle_type": "car", "scope": "previous"}, ctx_for((u, v)))
    assert spans(env) == [
        ("2020-01-01", "2020-12-31", "ok", ["U"]),
        ("2024-01-01", "2026-06-01", "ok", ["V"]),
    ]


def test_v8_previous_returns_one_period_when_no_earlier_differs() -> None:
    # v8: one period when there is no earlier differing period.
    env = run({"vehicle_type": "car", "scope": "previous"}, ctx_for((B,)))
    assert spans(env) == [("2025-01-01", "2026-06-01", "ok", ["B"])]
    env = run({"vehicle_type": "car", "scope": "previous"}, ctx_for(_chain()[:1]))
    assert spans(env) == [("2020-01-01", "2026-06-01", "ok", ["X"])]


def test_v8_previous_works_with_date_from_and_date_to() -> None:
    # v8: previous applies after merging, inside the requested window; the last
    # period is the one ending at hi.
    env = run(
        {"vehicle_type": "car", "scope": "previous",
         "date_from": "2022-01-01", "date_to": "2025-06-01"}
    )  # fmt: skip
    assert spans(env) == [
        ("2024-01-01", "2024-12-31", "ok", ["A"]),
        ("2025-01-01", "2025-06-01", "ok", ["B"]),
    ]
    env = run(
        {"vehicle_type": "car", "scope": "previous",
         "date_from": "2021-01-01", "date_to": "2024-06-30"}
    )  # fmt: skip
    assert spans(env) == [("2024-01-01", "2024-06-30", "ok", ["A"])]


def test_v8_limit_default_2_caps_candidates() -> None:
    # v8: limit default 2 (bounds 1..5 unchanged).
    recs = tuple(
        violation(f"{D}#R{i}", behavior_text="đèn đỏ", valid_from=date(2020, 1, 1))
        for i in range(4)
    )
    env = run({"vehicle_type": "car"}, ctx_for(recs))
    assert [len(p["candidates"]) for p in env.data["results"] if p["candidates"]] == [2]
    env5 = run({"vehicle_type": "car", "limit": 5}, ctx_for(recs))
    assert [len(p["candidates"]) for p in env5.data["results"] if p["candidates"]] == [
        4
    ]


def test_v8_period_text_closed_open_and_after_current() -> None:
    # v8: "từ dd/mm/yyyy đến dd/mm/yyyy" with end = valid_to - 1 day; "đến nay"
    # when valid_to is None or after ctx.current.
    future = violation(
        f"{D}#F", behavior_text="đèn đỏ f", valid_from=date(2025, 1, 1),
        valid_to=date(2027, 1, 1),
    )  # fmt: skip
    env = run({"vehicle_type": "car", "limit": 5})
    texts = {
        c["provision_id"].partition("#")[2]: c["period_text"]
        for p in env.data["results"]
        for c in p["candidates"]
    }
    assert texts["A"] == "từ 01/01/2020 đến 31/12/2024"
    assert texts["N"] == "từ 01/01/2023 đến 31/12/2023"
    assert texts["B"] == "từ 01/01/2025 đến nay"
    env = run({"vehicle_type": "car"}, ctx_for((future,)))
    got = [c for p in env.data["results"] for c in p["candidates"]]
    assert got and all(c["period_text"] == "từ 01/01/2025 đến nay" for c in got)


def test_v8_lookup_violation_candidates_have_no_period_text() -> None:
    # v8: lookup_violation candidates are unchanged.
    env = call(
        ctx_for(),
        "lookup_violation",
        {"behaviors": [BEHAVIOR], "as_of": "2025-06-01", "vehicle_type": "car"},
    )
    cands = env.data["results"][0]["candidates"]
    assert cands and all("period_text" not in c for c in cands)
