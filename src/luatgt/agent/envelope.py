"""The one result shape every agent tool returns (SPEC §17.3)."""

from datetime import date
from typing import Any, Literal

from pydantic import BaseModel

Status = Literal["ok", "not_found", "error"]


class Provenance(BaseModel):
    document_id: str
    provision_id: str
    citation: str
    valid_from: date
    valid_to: date | None
    source_url: str | None = None


class Envelope(BaseModel):
    result_id: str | None
    status: Status
    data: Any = None
    provenance: list[Provenance] = []
    hint: str | None = None  # what to change, on error or not_found


def error(hint: str, data: Any = None) -> Envelope:
    return Envelope(result_id=None, status="error", data=data, hint=hint)


def not_found(hint: str, data: Any = None) -> Envelope:
    return Envelope(result_id=None, status="not_found", data=data, hint=hint)
