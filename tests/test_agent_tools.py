"""Acceptance tests for the M9a step 2 agent tool layer.

Source: docs/plans/completed/m9a-agent-mcp.md "Step 2 detail" (Interface contract
and Design bullets) and docs/product/agent.md section 17.3. Fixtures are small
and in memory: no database, no network, no model.
"""

import json
from datetime import date
from typing import Any

import pytest

from luatgt.agent.envelope import Envelope, Provenance
from luatgt.agent.tools import TOOLS, ToolContext, call, openai_tools
from luatgt.generation.prompts import cite
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk

EARLIEST = date(2013, 7, 1)
CURRENT = date(2026, 6, 1)
D168 = "168/2024/NĐ-CP"
D100 = "100/2019/NĐ-CP"


def violation(pid: str, **kw: Any) -> Violation:
    fields: dict[str, Any] = {
        "provision_id": pid,
        "document_id": pid.partition("#")[0],
        "vehicle_type": "car",
        "behavior_text": "hành vi",
        "fine_min": 1_000_000,
        "fine_max": 2_000_000,
        "suspension_min_months": None,
        "suspension_max_months": None,
        "points_deducted": None,
        "other_penalties": (),
        "source_ids": (pid,),
        "valid_from": date(2025, 1, 1),
        "valid_to": None,
    }
    fields.update(kw)
    return Violation(**fields)


OLD_CAR = violation(
    f"{D100}#D5.K1.a",
    behavior_text="Không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    fine_min=400_000,
    fine_max=600_000,
    valid_from=date(2020, 1, 1),
    valid_to=date(2022, 1, 1),
)
CAR_LIGHT = violation(
    f"{D168}#D6.K2.a",
    behavior_text="Không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    fine_min=800_000,
    fine_max=1_000_000,
    points_deducted=4,
)
CAR_SPEED = violation(
    f"{D168}#D6.K3.b",
    behavior_text="Điều khiển xe chạy quá tốc độ quy định",
    fine_min=2_000_000,
    fine_max=3_000_000,
    points_deducted=2,
    other_penalties=("tịch thu phương tiện",),
)
CAR_ALCOHOL = violation(
    f"{D168}#D6.K9.c",
    behavior_text="Điều khiển xe có nồng độ cồn vượt quá mức quy định",
    fine_min=30_000_000,
    fine_max=40_000_000,
    suspension_min_months=22,
    suspension_max_months=24,
    points_deducted=10,
)
CAR_NOPOINT = violation(
    f"{D168}#D6.K4.a",
    behavior_text="Không mang theo giấy đăng ký xe",
    fine_min=200_000,
    fine_max=400_000,
    points_deducted=None,
)
MOTO_LIGHT = violation(
    f"{D168}#D7.K7.c",
    vehicle_type="motorbike",
    behavior_text="Không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    fine_min=4_000_000,
    fine_max=6_000_000,
    points_deducted=4,
)
ANY_VEHICLE = violation(
    f"{D168}#D9.K1.a",
    vehicle_type=None,
    behavior_text=(
        "Không đội mũ bảo hiểm, trừ các hành vi vi phạm quy định tại điểm b "
        "khoản 2 Điều này"
    ),
    fine_min=400_000,
    fine_max=600_000,
)
RECORDS = (
    OLD_CAR,
    CAR_LIGHT,
    CAR_SPEED,
    CAR_ALCOHOL,
    CAR_NOPOINT,
    MOTO_LIGHT,
    ANY_VEHICLE,
)

TIMELINE_PID = f"{D168}#D6"
HISTORY = {
    TIMELINE_PID: [
        {
            "provision_id": TIMELINE_PID,
            "content": "Nội dung Điều 6 bản đầu",
            "valid_from": date(2025, 1, 1),
            "valid_to": date(2026, 7, 1),
            "amended_by": None,
        },
        {
            "provision_id": TIMELINE_PID,
            "content": "Nội dung Điều 6 bản sửa",
            "valid_from": date(2026, 7, 1),
            "valid_to": None,
            "amended_by": "238/2026/NĐ-CP",
        },
    ],
    f"{D100}#D5": [
        {
            "provision_id": f"{D100}#D5",
            "content": "Nội dung Điều 5 NĐ 100",
            "valid_from": date(2020, 1, 1),
            "valid_to": date(2022, 1, 1),
            "amended_by": None,
        },
    ],
}


def fake_history(pid: str) -> list[dict[str, Any]] | None:
    return HISTORY.get(pid)


def tokens(text: str) -> set[str]:
    return set(text.lower().split())


class Spy:
    def __init__(self) -> None:
        self.match_calls: list[tuple[str, list[Violation], int]] = []
        self.search_calls: list[tuple[str, Any, str | None, int]] = []

    def match(
        self, text: str, records: Any, limit: int
    ) -> list[tuple[Violation, float]]:
        self.match_calls.append((text, list(records), limit))
        want = tokens(text)
        scored = [(r, len(want & tokens(r.behavior_text)) / len(want)) for r in records]
        scored = [(r, s) for r, s in scored if s > 0]
        return sorted(scored, key=lambda p: -p[1])[:limit]

    def search(
        self, query: str, period: Any, vehicle: str | None, limit: int
    ) -> list[tuple[Chunk, float]]:
        self.search_calls.append((query, period, vehicle, limit))
        if "không có kết quả" in query:
            return []
        chunk = Chunk(
            id=CAR_LIGHT.provision_id,
            text=CAR_LIGHT.behavior_text,
            document_id=D168,
            provision_ids=(CAR_LIGHT.provision_id,),
            valid_from=date(2025, 1, 1),
            valid_to=None,
        )
        return [(chunk, 0.9)]


@pytest.fixture
def spy() -> Spy:
    return Spy()


@pytest.fixture
def ctx(spy: Spy) -> ToolContext:
    return ToolContext(
        records=RECORDS,
        history=fake_history,
        earliest=EARLIEST,
        current=CURRENT,
        match=spy.match,
        search=spy.search,
        source_urls={D168: "https://example.test/168"},
    )


def iso(value: Any) -> str:
    return str(value)[:10]


def rid(r: Violation) -> str:
    return f"viol:{r.provision_id}@{r.valid_from.isoformat()}:{r.vehicle_type or 'any'}"


def lookup(ctx: ToolContext, **args: Any) -> Envelope:
    base = {"behaviors": ["đèn tín hiệu giao thông"], "as_of": "2025-06-01"}
    return call(ctx, "lookup_violation", {**base, **args})


# --- envelope (agent.md 17.3: one envelope, explicit not_found) ----------------


def test_envelope_shape_and_statuses(ctx: ToolContext) -> None:
    ok = call(ctx, "finish", {"type": "answer", "text": "x"})
    assert isinstance(ok, Envelope)
    assert ok.status == "ok"
    assert ok.hint is None
    assert isinstance(ok.provenance, list)
    err = call(ctx, "nope", {})
    nf = lookup(ctx, behaviors=["zzz"])
    assert {ok.status, err.status, nf.status} == {"ok", "error", "not_found"}


def test_envelope_models_dump_fields() -> None:
    p = Provenance(
        document_id=D168,
        provision_id=CAR_LIGHT.provision_id,
        citation=cite(CAR_LIGHT.provision_id),
        valid_from=date(2025, 1, 1),
        valid_to=None,
        source_url=None,
    )
    env = Envelope(
        result_id=None, status="ok", data={"a": 1}, provenance=[p], hint=None
    )
    dumped = env.model_dump(mode="json")
    assert set(dumped) >= {"result_id", "status", "data", "provenance", "hint"}
    assert dumped["provenance"][0]["document_id"] == D168


def test_provenance_carries_source_url(ctx: ToolContext) -> None:
    env = lookup(ctx)
    assert env.status == "ok"
    urls = {p.provision_id: p.source_url for p in env.provenance}
    assert urls[CAR_LIGHT.provision_id] == "https://example.test/168"


# --- call(): errors never raise, hint names the fix ---------------------------


def test_call_unknown_tool_is_error_with_hint(ctx: ToolContext) -> None:
    env = call(ctx, "delete_everything", {})
    assert env.status == "error"
    assert env.hint
    assert "resolve_date" in env.hint  # lists the allowed tool names


def test_call_extra_field_is_error(ctx: ToolContext) -> None:
    env = lookup(ctx, color="red")
    assert env.status == "error"
    assert env.hint
    assert "color" in env.hint


def test_call_limit_out_of_bound_is_error(ctx: ToolContext) -> None:
    env = lookup(ctx, limit=21)
    assert env.status == "error"
    assert env.hint
    assert "limit" in env.hint
    assert "20" in env.hint


def test_call_more_than_four_behaviors_is_error(ctx: ToolContext) -> None:
    env = lookup(ctx, behaviors=["a", "b", "c", "d", "e"])
    assert env.status == "error"
    assert env.hint
    assert "behaviors" in env.hint


def test_call_more_than_ten_ids_is_error(ctx: ToolContext) -> None:
    ids = [f"viol:{D168}#D6.K{i}.a@2025-01-01:car" for i in range(11)]
    env = call(ctx, "compute_total_fine", {"result_ids": ids, "as_of": "2025-06-01"})
    assert env.status == "error"
    assert env.hint
    assert "result_ids" in env.hint


def test_call_search_both_date_forms_or_none_is_error(ctx: ToolContext) -> None:
    both = call(
        ctx,
        "search_provisions",
        {"query": "đèn đỏ", "as_of": "2025-06-01", "date_from": "2025-01-01"},
    )
    none = call(ctx, "search_provisions", {"query": "đèn đỏ"})
    for env in (both, none):
        assert env.status == "error"
        assert env.hint


def test_call_accepts_json_string_args(ctx: ToolContext) -> None:
    env = call(ctx, "finish", json.dumps({"type": "refusal", "text": "không rõ"}))
    assert env.status == "ok"
    assert env.data["type"] == "refusal"


def test_call_invalid_json_string_is_error(ctx: ToolContext) -> None:
    env = call(ctx, "finish", "{not json")
    assert env.status == "error"
    assert env.hint


# --- resolve_date --------------------------------------------------------------


def test_resolve_date_from_question(ctx: ToolContext) -> None:
    env = call(ctx, "resolve_date", {"question": "Tôi vượt đèn đỏ ngày 15/03/2021"})
    assert env.status == "ok"
    assert env.data["source"] == "question"
    assert iso(env.data["from"]) == "2021-03-15"
    assert iso(env.data["to"]) == "2021-03-15"
    assert env.data["in_corpus_range"] is True


def test_resolve_date_default_today(ctx: ToolContext) -> None:
    env = call(ctx, "resolve_date", {"question": "Vượt đèn đỏ bị phạt bao nhiêu?"})
    assert env.data["source"] == "default_today"
    assert iso(env.data["from"]) == CURRENT.isoformat()
    assert iso(env.data["to"]) == CURRENT.isoformat()
    assert env.data["in_corpus_range"] is True


def test_resolve_date_out_of_corpus_range(ctx: ToolContext) -> None:
    before = call(ctx, "resolve_date", {"question": "Ngày 10/05/2009 tôi vượt đèn đỏ"})
    after = call(ctx, "resolve_date", {"question": "Ngày 10/05/2031 tôi vượt đèn đỏ"})
    assert before.data["in_corpus_range"] is False
    assert after.data["in_corpus_range"] is False


def test_resolve_date_question_over_2000_chars_is_error(ctx: ToolContext) -> None:
    env = call(ctx, "resolve_date", {"question": "a" * 2001})
    assert env.status == "error"
    assert env.hint


# --- search_provisions ---------------------------------------------------------


def test_search_as_of_returns_results_shape(ctx: ToolContext, spy: Spy) -> None:
    env = call(
        ctx,
        "search_provisions",
        {"query": "đèn đỏ", "as_of": "2025-06-01", "vehicle_type": "car"},
    )
    assert env.status == "ok"
    (row,) = env.data["results"]
    assert row["chunk_id"] == CAR_LIGHT.provision_id
    assert row["provision_ids"] == [CAR_LIGHT.provision_id]
    assert row["citation"] == cite(CAR_LIGHT.provision_id)
    assert row["text"] == CAR_LIGHT.behavior_text
    assert iso(row["valid_from"]) == "2025-01-01"
    assert row["valid_to"] is None
    assert row["score"] == pytest.approx(0.9)
    query, period, vehicle, limit = spy.search_calls[0]
    assert query == "đèn đỏ"
    assert tuple(period) == (date(2025, 6, 1), date(2025, 6, 1))
    assert vehicle == "car"
    assert limit == 5  # default


def test_search_date_range_and_limit_pass_through(ctx: ToolContext, spy: Spy) -> None:
    call(
        ctx,
        "search_provisions",
        {
            "query": "đèn đỏ",
            "date_from": "2024-01-01",
            "date_to": "2025-12-31",
            "limit": 20,
        },
    )
    _, period, vehicle, limit = spy.search_calls[0]
    assert tuple(period) == (date(2024, 1, 1), date(2025, 12, 31))
    assert vehicle is None
    assert limit == 20


def test_search_empty_is_not_found(ctx: ToolContext) -> None:
    env = call(
        ctx,
        "search_provisions",
        {"query": "không có kết quả", "as_of": "2025-06-01"},
    )
    assert env.status == "not_found"


def test_search_query_over_500_chars_is_error(ctx: ToolContext) -> None:
    env = call(ctx, "search_provisions", {"query": "a" * 501, "as_of": "2025-06-01"})
    assert env.status == "error"


# --- lookup_violation ----------------------------------------------------------


def test_lookup_filters_by_validity_valid_to_exclusive(
    ctx: ToolContext, spy: Spy
) -> None:
    last_day = lookup(ctx, as_of="2021-12-31")
    boundary = lookup(ctx, as_of="2022-01-01")
    before = lookup(ctx, as_of="2019-12-31")
    ids = [c["provision_id"] for c in last_day.data["results"][0]["candidates"]]
    assert ids == [OLD_CAR.provision_id]
    assert boundary.status == "not_found"  # 100/2019 ended, 168/2024 not yet
    assert before.status == "not_found"
    seen = [r.provision_id for r in spy.match_calls[0][1]]
    assert seen == [OLD_CAR.provision_id]  # match got only pre-filtered records


def test_lookup_vehicle_filter_keeps_vehicle_none(ctx: ToolContext, spy: Spy) -> None:
    lookup(ctx, behaviors=["mũ bảo hiểm"], vehicle_type="motorbike")
    passed = {r.provision_id for r in spy.match_calls[0][1]}
    assert passed == {MOTO_LIGHT.provision_id, ANY_VEHICLE.provision_id}


def test_lookup_without_vehicle_lists_every_type(ctx: ToolContext) -> None:
    env = lookup(ctx)
    cands = env.data["results"][0]["candidates"]
    assert {c["vehicle_type"] for c in cands} == {"car", "motorbike"}


def test_lookup_candidate_fields_and_citation(ctx: ToolContext) -> None:
    env = lookup(ctx, vehicle_type="car")
    assert env.status == "ok"
    (res,) = env.data["results"]
    assert res["behavior"] == "đèn tín hiệu giao thông"
    assert res["status"] == "ok"
    (cand,) = res["candidates"]
    assert cand["provision_id"] == CAR_LIGHT.provision_id
    assert cand["citation"] == cite(CAR_LIGHT.provision_id)
    assert cand["behavior_text"] == CAR_LIGHT.behavior_text
    assert cand["vehicle_type"] == "car"
    assert (cand["fine_min"], cand["fine_max"]) == (800_000, 1_000_000)
    assert cand["points"] == 4
    assert cand["suspension_min_months"] is None
    assert cand["suspension_max_months"] is None
    assert iso(cand["valid_from"]) == "2025-01-01"
    assert cand["valid_to"] is None
    assert cand["score"] == pytest.approx(1.0)
    assert "other_penalties" in cand


def test_lookup_per_behavior_results_and_limit(ctx: ToolContext, spy: Spy) -> None:
    env = lookup(
        ctx,
        behaviors=["đèn tín hiệu giao thông", "quá tốc độ"],
        vehicle_type="car",
        limit=3,
    )
    assert env.status == "ok"
    first, second = env.data["results"]
    assert first["behavior"] == "đèn tín hiệu giao thông"
    assert second["behavior"] == "quá tốc độ"
    # the token-overlap fake also scores CAR_ALCOHOL ("quá", "độ"); best first
    assert second["candidates"][0]["provision_id"] == CAR_SPEED.provision_id
    assert [c[2] for c in spy.match_calls] == [3, 3]


def test_lookup_not_found_only_when_all_behaviors_empty(ctx: ToolContext) -> None:
    mixed = lookup(ctx, behaviors=["đèn tín hiệu", "zzz"], vehicle_type="car")
    assert mixed.status == "ok"
    assert mixed.data["results"][1]["candidates"] == []
    assert mixed.data["results"][1]["status"] == "not_found"
    none = lookup(ctx, behaviors=["zzz", "yyy"], vehicle_type="car")
    assert none.status == "not_found"


def test_lookup_result_id_format(ctx: ToolContext) -> None:
    env = lookup(ctx, behaviors=["đèn tín hiệu giao thông", "mũ bảo hiểm"])
    ids = {
        c["provision_id"]: c["result_id"]
        for r in env.data["results"]
        for c in r["candidates"]
    }
    assert ids[CAR_LIGHT.provision_id] == rid(CAR_LIGHT)
    assert ids[MOTO_LIGHT.provision_id] == rid(MOTO_LIGHT)
    assert ids[ANY_VEHICLE.provision_id] == rid(ANY_VEHICLE)
    assert rid(ANY_VEHICLE).endswith(":any")


def test_lookup_concise_cuts_exception_list_detailed_keeps(ctx: ToolContext) -> None:
    concise = lookup(ctx, behaviors=["mũ bảo hiểm"], vehicle_type="motorbike")
    detailed = lookup(
        ctx,
        behaviors=["mũ bảo hiểm"],
        vehicle_type="motorbike",
        response_format="detailed",
    )
    c_text = concise.data["results"][0]["candidates"][0]["behavior_text"]
    d_text = detailed.data["results"][0]["candidates"][0]["behavior_text"]
    assert "trừ các hành vi" not in c_text
    assert c_text.startswith("Không đội mũ bảo hiểm")
    assert d_text == ANY_VEHICLE.behavior_text


def test_lookup_bad_response_format_is_error(ctx: ToolContext) -> None:
    env = lookup(ctx, response_format="verbose")
    assert env.status == "error"
    assert "concise" in (env.hint or "")


def test_lookup_behavior_over_500_chars_is_error(ctx: ToolContext) -> None:
    assert lookup(ctx, behaviors=["a" * 501]).status == "error"


def test_lookup_zero_behaviors_is_error(ctx: ToolContext) -> None:
    assert lookup(ctx, behaviors=[]).status == "error"


# --- get_provision -------------------------------------------------------------


def test_get_provision_by_id_returns_version_at_as_of(ctx: ToolContext) -> None:
    env = call(ctx, "get_provision", {"ref": TIMELINE_PID, "as_of": "2025-06-01"})
    assert env.status == "ok"
    assert env.data["provision_id"] == TIMELINE_PID
    assert env.data["citation"] == cite(TIMELINE_PID)
    assert iso(env.data["as_of"]) == "2025-06-01"
    assert env.data["text"] == "Nội dung Điều 6 bản đầu"
    assert [(iso(t["valid_from"]), t["amended_by"]) for t in env.data["timeline"]] == [
        ("2025-01-01", None),
        ("2026-07-01", "238/2026/NĐ-CP"),
    ]
    assert env.data["timeline"][0]["valid_to"] is not None


def test_get_provision_version_boundary(ctx: ToolContext) -> None:
    env = call(ctx, "get_provision", {"ref": TIMELINE_PID, "as_of": "2026-07-01"})
    assert env.data["text"] == "Nội dung Điều 6 bản sửa"


def test_get_provision_by_citation_text(ctx: ToolContext) -> None:
    env = call(
        ctx,
        "get_provision",
        {"ref": cite(TIMELINE_PID), "as_of": "2025-06-01"},
    )
    assert env.status == "ok"
    assert env.data["provision_id"] == TIMELINE_PID
    assert env.data["text"] == "Nội dung Điều 6 bản đầu"


def test_get_provision_no_version_at_as_of_has_timeline(ctx: ToolContext) -> None:
    env = call(ctx, "get_provision", {"ref": TIMELINE_PID, "as_of": "2024-06-01"})
    assert env.status == "not_found"
    assert env.data["text"] is None
    assert len(env.data["timeline"]) == 2


def test_get_provision_unknown_is_not_found(ctx: ToolContext) -> None:
    env = call(ctx, "get_provision", {"ref": f"{D168}#D999", "as_of": "2025-06-01"})
    assert env.status == "not_found"


def test_get_provision_ref_over_200_chars_is_error(ctx: ToolContext) -> None:
    env = call(ctx, "get_provision", {"ref": "a" * 201, "as_of": "2025-06-01"})
    assert env.status == "error"


# --- compute_total_fine --------------------------------------------------------


def total(ctx: ToolContext, records: list[Violation], as_of: str) -> Envelope:
    return call(
        ctx,
        "compute_total_fine",
        {"result_ids": [rid(r) for r in records], "as_of": as_of},
    )


def test_total_sums_fines_and_takes_max_points(ctx: ToolContext) -> None:
    env = total(ctx, [CAR_LIGHT, CAR_SPEED], "2025-06-01")
    assert env.status == "ok"
    assert env.data["fine_min"] == 2_800_000
    assert env.data["fine_max"] == 4_000_000
    assert env.data["points"] == 4  # max(4, 2), not the sum
    assert len(env.data["rows"]) == 2
    assert "tịch thu phương tiện" in json.dumps(
        env.data["other_penalties"], ensure_ascii=False
    )


def test_total_points_null_before_2025(ctx: ToolContext) -> None:
    env = total(ctx, [OLD_CAR], "2021-06-01")
    assert env.status == "ok"
    assert env.data["fine_min"] == 400_000
    assert env.data["points"] is None


def test_total_points_zero_when_a_row_suspends(ctx: ToolContext) -> None:
    env = total(ctx, [CAR_LIGHT, CAR_ALCOHOL], "2025-06-01")
    assert env.data["points"] == 0
    assert env.data["fine_max"] == 41_000_000
    assert env.data["suspensions"]


def test_total_null_points_count_as_zero(ctx: ToolContext) -> None:
    only_null = total(ctx, [CAR_NOPOINT], "2025-06-01")
    assert only_null.data["points"] == 0
    mixed = total(ctx, [CAR_NOPOINT, CAR_SPEED], "2025-06-01")
    assert mixed.data["points"] == 2


def test_total_resolves_result_ids_from_lookup_statelessly(
    ctx: ToolContext, spy: Spy
) -> None:
    looked = lookup(ctx, vehicle_type="car")
    cand = looked.data["results"][0]["candidates"][0]
    fresh = ToolContext(
        records=RECORDS,
        history=fake_history,
        earliest=EARLIEST,
        current=CURRENT,
        match=Spy().match,
        search=Spy().search,
    )
    env = call(
        fresh,
        "compute_total_fine",
        {"result_ids": [cand["result_id"]], "as_of": "2025-06-01"},
    )
    assert env.status == "ok"
    assert env.data["fine_min"] == CAR_LIGHT.fine_min
    assert env.data["fine_max"] == CAR_LIGHT.fine_max
    assert env.data["points"] == 4


def test_total_unknown_id_is_not_found_and_hint_names_it(ctx: ToolContext) -> None:
    bad = f"viol:{D168}#D404.K1.a@2025-01-01:car"
    env = call(
        ctx,
        "compute_total_fine",
        {"result_ids": [rid(CAR_LIGHT), bad], "as_of": "2025-06-01"},
    )
    assert env.status == "not_found"
    assert env.hint
    assert bad in env.hint


def test_total_garbage_id_is_not_found(ctx: ToolContext) -> None:
    env = call(
        ctx,
        "compute_total_fine",
        {"result_ids": ["not-an-id"], "as_of": "2025-06-01"},
    )
    assert env.status == "not_found"
    assert "not-an-id" in (env.hint or "")


def test_total_duplicate_id_is_error(ctx: ToolContext) -> None:
    env = total(ctx, [CAR_LIGHT, CAR_LIGHT], "2025-06-01")
    assert env.status == "error"
    assert env.hint


def test_total_record_not_valid_at_as_of_is_error(ctx: ToolContext) -> None:
    env = total(ctx, [CAR_LIGHT, OLD_CAR], "2025-06-01")
    assert env.status == "error"
    assert env.hint
    assert rid(OLD_CAR) in env.hint


# --- finish --------------------------------------------------------------------


def test_finish_returns_args_as_data(ctx: ToolContext) -> None:
    args = {
        "type": "answer",
        "text": "Phạt 800.000 đồng.",
        "rows": [rid(CAR_LIGHT)],
        "names": ["Vượt đèn đỏ"],
        "citations": [CAR_LIGHT.provision_id],
    }
    env = call(ctx, "finish", args)
    assert env.status == "ok"
    assert env.data == args


def test_finish_bad_type_or_long_text_is_error(ctx: ToolContext) -> None:
    assert call(ctx, "finish", {"type": "maybe", "text": "x"}).status == "error"
    assert call(ctx, "finish", {"type": "answer", "text": "x" * 4001}).status == "error"


# --- registry and OpenAI tool schema -------------------------------------------

NAMES = {
    "resolve_date",
    "search_provisions",
    "lookup_violation",
    "get_provision",
    "compute_total_fine",
    "finish",
}


def test_tools_registry_has_six_tools() -> None:
    assert set(TOOLS) == NAMES


def test_openai_tools_shape() -> None:
    tools = openai_tools()
    assert len(tools) == 6
    assert {t["function"]["name"] for t in tools} == NAMES
    for t in tools:
        assert t["type"] == "function"
        fn = t["function"]
        assert fn["description"]
        assert fn["parameters"]["type"] == "object"
        assert "properties" in fn["parameters"]
