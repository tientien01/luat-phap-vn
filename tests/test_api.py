from dataclasses import replace
from datetime import date
from importlib.util import find_spec
from uuid import UUID

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient

from luatgt.generation.generate import Generated
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.retrieval.query_understanding import Query

TODAY = date(2026, 6, 1)
QUESTION = "Xe máy vượt đèn đỏ bị phạt bao nhiêu?"
DOCUMENT_ID = "168/2024/NĐ-CP"
PROVISION_ID = f"{DOCUMENT_ID}#D7.K7.c"
ANSWER = (
    "Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng theo điểm c khoản 7 Điều 7 "
    "Nghị định 168/2024/NĐ-CP."
)
CHUNK = Chunk(
    id=PROVISION_ID,
    text="Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;",
    document_id=DOCUMENT_ID,
    provision_ids=(PROVISION_ID,),
    valid_from=date(2025, 1, 1),
    valid_to=date(2026, 7, 1),
)
RECORD = Violation(
    provision_id=PROVISION_ID,
    document_id=DOCUMENT_ID,
    vehicle_type="motorcycle",
    behavior_text=CHUNK.text,
    fine_min=4_000_000,
    fine_max=6_000_000,
    suspension_min_months=None,
    suspension_max_months=None,
    points_deducted=4,
    other_penalties=(),
    source_ids=(PROVISION_ID,),
    valid_from=CHUNK.valid_from,
    valid_to=CHUNK.valid_to,
)
GENERATED = Generated(
    text=ANSWER,
    ranked=(CHUNK,),
    context=(CHUNK,),
    query=Query("fine_lookup", "motorcycle", QUESTION),
)


class FakePipeline:
    def __init__(self, result: Generated | Exception = GENERATED) -> None:
        self.result = result
        self.calls: list[tuple[str, date, date | None]] = []

    def answer(self, question: str, current: date, as_of: date | None) -> Generated:
        self.calls.append((question, current, as_of))
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def api_client(
    pipeline: FakePipeline, *, raise_server_exceptions: bool = True
) -> TestClient:
    # Keep test collection working on the worktree before the API is implemented.
    assert find_spec("luatgt.api") and find_spec("luatgt.api.main"), (
        "M5 step 7 API is missing (expected luatgt.api.main.create_app)"
    )
    from luatgt.api.main import create_app

    return TestClient(
        create_app(pipeline=pipeline, today=lambda: TODAY),
        raise_server_exceptions=raise_server_exceptions,
    )


# Source: SPEC §9 and M5 API decision #4 (a).
def test_health_returns_ok() -> None:
    pipeline = FakePipeline()
    with api_client(pipeline) as client:
        response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert pipeline.calls == []


# Source: SPEC §9 and M5 step 7.
def test_ask_returns_response_schema_citation_and_unique_trace_id() -> None:
    pipeline = FakePipeline()
    request = {"question": QUESTION, "as_of": None}
    with api_client(pipeline) as client:
        first = client.post("/api/ask", json=request)
        second = client.post("/api/ask", json=request)

    assert first.status_code == second.status_code == 200
    body = first.json()
    assert body.keys() == {
        "answer",
        "as_of_used",
        "as_of_until",
        "intent",
        "citations",
        "structured",
        "confidence",
        "trace_id",
    }
    assert body["answer"] == ANSWER
    assert body["intent"] == "fine_lookup"
    (citation,) = body["citations"]
    assert citation["provision_id"] == PROVISION_ID
    assert citation["document_title"].strip()
    assert "điểm c khoản 7 Điều 7" in citation["path"]
    assert citation["content"] == CHUNK.text
    assert citation["valid_from"] == "2025-01-01"
    assert citation["valid_to"] == "2026-07-01"
    assert UUID(body["trace_id"]) != UUID(second.json()["trace_id"])
    assert pipeline.calls == [(QUESTION, TODAY, None), (QUESTION, TODAY, None)]


# Source: SPEC §9, US-02 AC1, and task card item 3.
@pytest.mark.parametrize(
    ("question", "as_of", "period", "expected_date"),
    [
        (
            QUESTION,
            date(2025, 3, 5),
            (date(2025, 3, 5), date(2025, 3, 5)),
            date(2025, 3, 5),
        ),
        (QUESTION, None, None, TODAY),
        (
            "ô tô vượt đèn đỏ tháng 3/2021",
            None,
            (date(2021, 3, 1), date(2021, 3, 31)),
            date(2021, 3, 1),
        ),
    ],
    ids=["explicit-date", "injected-today", "start-of-period"],
)
def test_ask_passes_explicit_date_and_reports_date_used(
    question: str,
    as_of: date | None,
    period: tuple[date, date] | None,
    expected_date: date,
) -> None:
    pipeline = FakePipeline(replace(GENERATED, period=period, ranked=(), context=()))
    request = {"question": question}
    if as_of is not None:
        request["as_of"] = as_of.isoformat()

    with api_client(pipeline) as client:
        response = client.post("/api/ask", json=request)

    assert response.status_code == 200
    assert pipeline.calls == [(question, TODAY, as_of)]
    assert response.json()["as_of_used"] == expected_date.isoformat()


# Source: M5 step 7 trust-boundary validation and M5 API decision #4 (a).
@pytest.mark.parametrize(
    "request_body",
    [
        {"question": ""},
        {"question": " \t\n "},
        {"question": "a" * 1001},
        {"question": QUESTION, "as_of": "2025-02-30"},
    ],  # stream: true is accepted since M6a step 4 (SSE)
    ids=["empty", "whitespace", "too-long", "invalid-date"],
)
def test_ask_rejects_invalid_request_before_calling_pipeline(
    request_body: dict[str, str | bool],
) -> None:
    pipeline = FakePipeline()
    with api_client(pipeline) as client:
        response = client.post("/api/ask", json=request_body)

    assert response.status_code == 422
    assert pipeline.calls == []


# Source: US-05 AC1/AC3, US-02 AC4, and task card item 5.
@pytest.mark.parametrize(
    ("refusal", "question", "as_of"),
    [
        ("out_of_scope", "thủ tục ly hôn?", None),
        ("out_of_range", QUESTION, "2099-01-01"),
    ],
    ids=["out-of-scope", "out-of-range"],
)
def test_ask_returns_readable_refusal_without_citations_or_penalties(
    refusal: str, question: str, as_of: str | None
) -> None:
    sentinel = "KHÔNG TÌM THẤY QUY ĐỊNH"
    pipeline = FakePipeline(
        replace(GENERATED, text=sentinel, refusal=refusal, records=(RECORD,))
    )
    with api_client(pipeline) as client:
        response = client.post("/api/ask", json={"question": question, "as_of": as_of})

    assert response.status_code == 200
    body = response.json()
    assert body["citations"] == []
    assert body["structured"] is None
    assert body["confidence"] == "low"
    assert body["answer"].strip()
    assert body["answer"].strip().casefold() != sentinel.casefold()


# Source: US-06 AC2 and SPEC §9.
def test_ask_preserves_low_confidence() -> None:
    pipeline = FakePipeline(replace(GENERATED, confidence="low"))
    with api_client(pipeline) as client:
        response = client.post("/api/ask", json={"question": QUESTION})

    assert response.status_code == 200
    assert response.json()["confidence"] == "low"


# Source: SPEC §9 and task card item 7.
@pytest.mark.parametrize(
    "records", [(RECORD,), ()], ids=["with-records", "without-records"]
)
def test_ask_serializes_structured_records_or_null(
    records: tuple[Violation, ...],
) -> None:
    pipeline = FakePipeline(replace(GENERATED, records=records))
    with api_client(pipeline) as client:
        response = client.post("/api/ask", json={"question": QUESTION})

    assert response.status_code == 200
    structured = response.json()["structured"]
    if not records:
        assert structured is None
    else:
        assert isinstance(structured, list)
        (penalty,) = structured
        assert isinstance(penalty, dict)
        assert penalty["fine_min"] == RECORD.fine_min
        assert penalty["fine_max"] == RECORD.fine_max
        assert penalty["points_deducted"] == RECORD.points_deducted


# Source: Task card item 8 and M5 step 7 trust boundary.
def test_ask_maps_pipeline_exception_to_502_without_leaking_details() -> None:
    internal_message = "internal upstream error: private backend details"
    pipeline = FakePipeline(RuntimeError(internal_message))
    with api_client(pipeline, raise_server_exceptions=False) as client:
        response = client.post("/api/ask", json={"question": QUESTION})

    assert response.status_code == 502
    assert internal_message not in response.text
    assert pipeline.calls == [(QUESTION, TODAY, None)]
