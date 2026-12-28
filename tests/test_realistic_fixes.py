"""Faults found on realistic questions (plan realistic-questions, step 3):
accident Clauses, licence records, vehicle types, comparisons of two acts."""

import json
import os
from dataclasses import replace
from datetime import date
from types import SimpleNamespace
from typing import Any

import pytest

from luatgt.agent.guard import Evidence, check_finish
from luatgt.agent.tools import FinishArgs, ToolContext, call, violation_id
from luatgt.generation.accident import (
    CRIMINAL_NOTE,
    mentions_accident,
    replaced_ids,
    with_criminal_note,
)
from luatgt.generation.claims import unsourced
from luatgt.generation.generate import Pipeline
from luatgt.generation.prompts import render_records
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.ingest.subject import with_subjects
from luatgt.retrieval.query_understanding import Query, parse
from luatgt.retrieval.temporal import question_period

DOC = "168/2024/NĐ-CP"
START = date(2025, 1, 1)
TODAY = date(2026, 12, 28)
RED = "Không chấp hành hiệu lệnh của đèn tín hiệu giao thông"
NO_LICENCE = "Không có giấy phép lái xe hoặc giấy phép lái xe bị tẩy xóa;"


def rec(path: str, vehicle: str | None, text: str, low: int, high: int,
        points: int | None = None) -> Violation:  # fmt: skip
    pid = f"{DOC}#{path}"
    return Violation(pid, DOC, vehicle, text, low * 10**6, high * 10**6, None, None,
                     points, (), (pid,), START, None)  # fmt: skip


BIKE_RED = rec("D7.K7.c", "motorbike", RED + ";", 4, 6, 4)
CAR_RED = rec("D6.K9.b", "car", RED + ";", 18, 20, 4)
BIKE_PHONE = rec("D7.K8.a", "motorbike", "Một hành vi khác hẳn", 1, 2)
CAR_PHONE = rec("D6.K5.h", "car", "Dùng tay cầm điện thoại", 4, 6, 4)
BIKE_GRAVER = rec(
    "D7.K10.b", "motorbike",
    "Vi phạm quy định tại một trong các điểm, khoản sau của Điều này mà gây tai "
    "nạn giao thông: điểm a khoản 1; điểm c, điểm d khoản 7 Điều này.",
    10, 14, 10,
)  # fmt: skip
SMALL = rec("D18.K5.a", None, NO_LICENCE, 2, 4)
CAR_NONE = rec("D18.K9.b", None, NO_LICENCE, 18, 20)
RECORDS = (BIKE_RED, CAR_RED, BIKE_PHONE, CAR_PHONE, BIKE_GRAVER, SMALL, CAR_NONE)


def chunk(r: Violation, lead: str = "") -> Chunk:
    text = f"[header]\n{lead}\n{r.behavior_text}"
    return Chunk(r.provision_id, text, DOC, (r.provision_id,), START, None)


def context(records: tuple[Violation, ...] = RECORDS) -> ToolContext:
    def match(text: str, pool: Any, limit: int) -> list[tuple[Violation, float]]:
        return [(r, 0.99) for r in pool if r.behavior_text.startswith(text)][:limit]

    ids = frozenset(r.provision_id for r in records)
    return ToolContext(records, lambda _: None, START, TODAY, match,
                       lambda *_: [], corpus_ids=ids)  # fmt: skip


def seen(*records: Violation) -> Evidence:
    return Evidence(
        {violation_id(r) for r in records}, {r.provision_id for r in records}
    )


# --- accidents


def test_accident_clause_names_points_not_its_whole_article() -> None:
    assert replaced_ids(BIKE_GRAVER) == (
        f"{DOC}#D7.K1.a", f"{DOC}#D7.K7.c", f"{DOC}#D7.K7.d",
    )  # fmt: skip
    assert replaced_ids(BIKE_RED) == ()


def test_lookup_links_the_graver_violation_and_finish_may_use_it() -> None:
    args = {"behaviors": [RED], "as_of": "2026-12-28", "vehicle_type": "motorbike"}
    env = call(context(), "lookup_violation", args)
    linked = env.data["results"][0]["candidates"][0]["if_accident"]
    assert linked["result_id"] == violation_id(BIKE_GRAVER)
    assert (linked["fine_min"], linked["points"]) == (10_000_000, 10)
    evidence = Evidence()
    evidence.add("lookup_violation", env)
    assert linked["result_id"] in evidence.result_ids


def test_base_and_graver_are_never_added() -> None:
    ids = [violation_id(BIKE_RED), violation_id(BIKE_GRAVER)]
    env = call(context(), "compute_total_fine",
               {"result_ids": ids, "as_of": "2026-12-28"})  # fmt: skip
    assert env.status == "error"

    def problems(text: str) -> tuple[str, ...]:
        args = FinishArgs(type="answer", text=text, rows=ids, citations=[])
        return check_finish(context(), args, seen(BIKE_RED, BIKE_GRAVER)).problems

    assert problems("Tổng 14.000.000 đồng đến 20.000.000 đồng")
    # both may be shown side by side: "có gây tai nạn thì nặng hơn bao nhiêu?"
    assert problems("Gây tai nạn thì bị phạt nặng hơn") == ()


@pytest.mark.parametrize(
    ("question", "noted"),
    [
        ("tông người ta chết thì sao", True),
        ("gây tai nạn làm nạn nhân tử vong", True),
        ("đụng xe làm họ bị thương nặng", True),
        ("xe chết máy giữa đường, người đi sau tông vào", False),
        ("gây tai nạn trầy xước nhẹ", False),
    ],
)
def test_death_or_serious_injury_adds_the_criminal_note(
    question: str, noted: bool
) -> None:
    assert (CRIMINAL_NOTE in with_criminal_note("Phạt tiền.", question)) is noted
    assert mentions_accident(question)


# --- who a record applies to


def test_licence_records_get_vehicle_and_engine_size() -> None:
    small = "người điều khiển xe mô tô hai bánh có dung tích xi-lanh đến 125 cm3"
    car = "người điều khiển xe ô tô và các loại xe tương tự xe ô tô"
    lead = (
        "Phạt tiền từ 2 đồng đến 4 đồng đối với {} thực hiện một trong các hành vi sau:"
    )
    chunks = [chunk(SMALL, lead.format(small)), chunk(CAR_NONE, lead.format(car))]
    got = with_subjects([SMALL, CAR_NONE, BIKE_RED], chunks)
    assert [r.vehicle_type for r in got] == ["motorbike", "car", "motorbike"]
    assert [r.applies_to for r in got] == [small, car, None]


def test_no_points_without_a_licence() -> None:
    small = replace(SMALL, vehicle_type="motorbike")
    ids = [violation_id(small), violation_id(BIKE_RED)]
    env = call(context((small, BIKE_RED)), "compute_total_fine",
               {"result_ids": ids, "as_of": "2026-12-28"})  # fmt: skip
    assert (env.data["fine_min"], env.data["points"]) == (6_000_000, 0)


# --- vehicle types


def test_each_vehicle_may_have_its_own_total() -> None:
    records = (BIKE_RED, BIKE_PHONE, CAR_RED, CAR_PHONE)
    text = (
        "Xe máy tổng từ 5.000.000 đồng đến 8.000.000 đồng; "
        "ô tô tổng từ 22.000.000 đồng đến 26.000.000 đồng"
    )

    def problems(text: str) -> tuple[str, ...]:
        args = FinishArgs(type="answer", text=text, citations=[],
                          rows=[violation_id(r) for r in records])  # fmt: skip
        return check_finish(context(records), args, seen(*records)).problems

    assert problems(text) == ()
    assert problems("Tổng từ 27.000.000 đồng đến 34.000.000 đồng")  # both vehicles


def added(question: str, vehicle: str | None, first: Violation) -> list[str]:
    chunks = [chunk(r) for r in RECORDS]
    pipe = Pipeline(SimpleNamespace(name="x"), chunks, None, records=RECORDS)  # type: ignore[arg-type]
    query = Query("fine_lookup", vehicle, question)
    ctx, _, _ = pipe.prompt(question, TODAY, [chunk(first)], (TODAY, TODAY), query)
    return [c.id.split("#")[1] for c in ctx[1:]]


def test_no_vehicle_named_adds_the_same_act_of_the_others() -> None:
    assert added("vượt đèn đỏ phạt nhiêu", None, BIKE_RED) == ["D6.K9.b"]
    assert added("xe máy vượt đèn đỏ phạt nhiêu", "motorbike", BIKE_RED) == []


def test_accident_adds_the_graver_clause() -> None:
    question = "xe máy vượt đèn đỏ rồi tông người ta"
    assert added(question, "motorbike", BIKE_RED) == ["D7.K10.b"]


# --- routing, traces


@pytest.mark.parametrize(
    ("question", "intent"),
    [
        ("chạy quá tốc độ hay đi ngược chiều bị nặng hơn", "multi_violation"),
        ("vượt đèn đỏ nay so với trước đây thay đổi sao", "compare_over_time"),
        ("vượt đèn đỏ năm 2021 với bây giờ", "compare_over_time"),
        ("Luật mới phạt vượt đèn đỏ nặng hơn bao nhiêu", "compare_over_time"),
        ("Mức phạt vượt đèn đỏ có đổi không", "compare_over_time"),
    ],
)
def test_comparing_two_acts_is_not_over_time(question: str, intent: str) -> None:
    reply = json.dumps({"intent": "compare_over_time", "rewritten_query": "x"})
    assert parse(reply, question).intent == intent


def test_importing_deepeval_brings_no_langfuse_key_back() -> None:
    pytest.importorskip("deepeval")
    assert not os.environ.get("LANGFUSE_PUBLIC_KEY")
    assert not os.environ.get("LANGFUSE_SECRET_KEY")


# --- review findings, 2026-12-28


@pytest.mark.parametrize(
    "question",
    [
        "Bằng lái hết hạn cả năm rồi",
        "bằng hết hạn hơn năm rồi",
        "mới mua xe hai năm trước",
        "Bằng hết hạn từ tháng trước, giờ chạy có sao không",
        "bằng hết hạn từ 3/2025",
        "đậu xe trên đường 30/4/75",
        "đường 3/2/10 cấm rẽ trái",
        "Xe đăng ký ở Hà Nội năm 2023",
        "mua xe từ năm 2019",
        "chạy xe hơn 20 năm rồi",
    ],
)
def test_no_violation_date(question: str) -> None:
    assert question_period(question, TODAY) == (TODAY, TODAY)


def test_violation_date_beside_a_paper_date() -> None:
    got = question_period("không đăng ký xe bị phạt năm 2022", TODAY)
    assert got == (date(2022, 1, 1), date(2022, 12, 31))


@pytest.mark.parametrize(
    "question",
    [
        "Cán bộ bảo vượt đèn đỏ bị phạt",
        "đụng đâu phạt đó",
        "vượt đèn đỏ không gây tai nạn",
        "vượt đèn đỏ mà không đụng ai",
    ],
)
def test_no_accident_told(question: str) -> None:
    assert not mentions_accident(question)


@pytest.mark.parametrize(
    ("question", "noted"),
    [
        ("tông xe, nạn nhân không qua khỏi", True),
        ("tai nạn, hai người đã mất", True),
        ("tai nạn nhưng không có người bị thương nặng", False),
    ],
)
def test_criminal_note_wording(question: str, noted: bool) -> None:
    assert (CRIMINAL_NOTE in with_criminal_note("Phạt tiền.", question)) is noted


@pytest.mark.parametrize(
    ("answer", "question", "ok"),
    [
        ("Bạn không bị phạt tù", "", True),
        ("Lỗi này không quy định trừ điểm", "", True),
        ("Cũng không bị áp dụng tước giấy phép lái xe", "", True),
        ("Chạy 68 km/h là vượt 8 km/h", "chạy 68 trong khu 60", True),
        ("Chạy 68 km/h là vượt 9 km/h", "chạy 68 trong khu 60", False),
        ("Bạn bị phạt tù", "có bị phạt tù không", False),
    ],
)
def test_claims_denied_or_given(answer: str, question: str, ok: bool) -> None:
    assert (unsourced(answer, [], [], question) == []) is ok


def test_graver_clause_is_explained_to_the_fast_path() -> None:
    assert "không cộng hai mức" in render_records([BIKE_RED, BIKE_GRAVER])
    assert "không cộng hai mức" not in render_records([BIKE_RED, CAR_RED])
