"""Shared fixtures for the M9a step 3 MCP tests (not a test module).

Source: docs/plans/completed/m9a-agent-mcp.md "Step 3 detail" (Interface). A small
in-memory `ToolContext`: no database, no network, no model.
"""

from datetime import date
from typing import Any

from luatgt.agent.tools import ToolContext
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk

D168 = "168/2024/NĐ-CP"
AS_OF = "2025-06-01"
BEFORE_ANY_VERSION = "2024-01-01"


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
)
RECORDS = (CAR_LIGHT, CAR_SPEED)


def rid(r: Violation) -> str:
    return f"viol:{r.provision_id}@{r.valid_from.isoformat()}:{r.vehicle_type or 'any'}"


LIGHT_ID = rid(CAR_LIGHT)
SPEED_ID = rid(CAR_SPEED)
LIGHT_PID = CAR_LIGHT.provision_id
UNKNOWN_RESULT_ID = f"viol:{D168}#D99.K1.a@2025-01-01:car"
UNKNOWN_PID = f"{D168}#D99.K1.a"

HISTORY: dict[str, list[dict[str, Any]]] = {
    LIGHT_PID: [
        {
            "provision_id": LIGHT_PID,
            "content": (
                "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người "
                "điều khiển xe không chấp hành hiệu lệnh của đèn tín hiệu."
            ),
            "valid_from": date(2025, 1, 1),
            "valid_to": None,
            "amended_by": None,
        }
    ],
}

ANSWER_OK = (
    "Phạt tiền từ 800.000 đồng đến 1.000.000 đồng theo điểm a khoản 2 "
    f"Điều 6 Nghị định {D168}."
)
ANSWER_WRONG_AMOUNT = (
    "Phạt tiền từ 5.000.000 đồng đến 6.000.000 đồng theo điểm a khoản 2 "
    f"Điều 6 Nghị định {D168}."
)


def fake_history(pid: str) -> list[dict[str, Any]] | None:
    return HISTORY.get(pid)


def fake_match(text: str, records: Any, limit: int) -> list[tuple[Violation, float]]:
    want = set(text.lower().split())
    scored = []
    for r in records:
        have = set(r.behavior_text.lower().split())
        if want & have:
            scored.append((r, len(want & have) / len(want)))
    return sorted(scored, key=lambda p: -p[1])[:limit]


def fake_search(
    query: str, period: Any, vehicle: str | None, limit: int
) -> list[tuple[Chunk, float]]:
    if "không có kết quả" in query:
        return []
    chunk = Chunk(
        id=LIGHT_PID,
        text=CAR_LIGHT.behavior_text,
        document_id=D168,
        provision_ids=(LIGHT_PID,),
        valid_from=date(2025, 1, 1),
        valid_to=None,
    )
    return [(chunk, 0.9)]


def make_context(**overrides: Any) -> ToolContext:
    fields: dict[str, Any] = {
        "records": RECORDS,
        "history": fake_history,
        "earliest": date(2013, 7, 1),
        "current": date(2026, 6, 1),
        "match": fake_match,
        "search": fake_search,
        "source_urls": {D168: "https://example.test/168"},
        "corpus_ids": {LIGHT_PID, CAR_SPEED.provision_id},
    }
    fields.update(overrides)
    return ToolContext(**fields)


class AskPipeline:
    """Enough of the pipeline for create_app; /api/ask is not the subject."""

    def __init__(self) -> None:
        self.calls = 0

    def answer(self, question: str, current: date, as_of: date | None) -> Any:
        from test_api import GENERATED

        self.calls += 1
        return GENERATED
