"""Answer shapes of `/api/ask` (SPEC §9): the response model, its citation
cards and how a pipeline result becomes one. Shared by the fast path and the
agent path (`api/agent.py`)."""

from collections.abc import Collection
from dataclasses import asdict
from datetime import date
from typing import Any

from pydantic import BaseModel

from luatgt.generation.citations import parse_citations
from luatgt.generation.generate import Generated
from luatgt.generation.prompts import cite
from luatgt.generation.verify import raw_ids
from luatgt.ingest.index import doc_label

MESSAGES = {
    "out_of_scope": (
        "Câu hỏi nằm ngoài phạm vi hỗ trợ. Hệ thống chỉ trả lời về xử phạt vi phạm "
        "hành chính và quy tắc giao thông đường bộ Việt Nam."
    ),
    "out_of_range": "Ngày được hỏi nằm ngoài phạm vi dữ liệu của hệ thống.",
    None: "Không tìm thấy quy định phù hợp để trả lời câu hỏi này.",
}


class Citation(BaseModel):
    provision_id: str
    document_title: str
    path: str
    content: str
    valid_from: date | None
    valid_to: date | None


class AskResponse(BaseModel):
    answer: str
    as_of_used: date
    as_of_until: date | None = None  # last day when the period spans several
    intent: str | None
    citations: list[Citation]
    structured: list[dict[str, Any]] | None
    confidence: str
    trace_id: str


def _related(a: str, b: str) -> bool:
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


def citations(gen: Generated, known: Collection[str] | None = None) -> list[Citation]:
    """Each id the answer cites, with the context text that backs it; an id
    outside `known` (the corpus) gets no card, not its parent's text."""
    out: list[Citation] = []
    for pid in dict.fromkeys(parse_citations(gen.text) + raw_ids(gen.text)):
        if known is not None and pid not in known:
            continue
        chunk = next(
            (c for c in gen.context if any(_related(pid, p) for p in c.provision_ids)),
            None,
        )
        if chunk is not None:
            out.append(
                Citation(
                    provision_id=pid,
                    document_title=doc_label(chunk.document_id),
                    path=cite(pid),
                    content=chunk.text,
                    valid_from=chunk.valid_from,
                    valid_to=chunk.valid_to,
                )
            )
            continue
        record = next((r for r in gen.records if _related(pid, r.provision_id)), None)
        if record is not None:
            out.append(
                Citation(
                    provision_id=pid,
                    document_title=doc_label(record.document_id),
                    path=cite(pid),
                    content=record.behavior_text,
                    valid_from=record.valid_from,
                    valid_to=record.valid_to,
                )
            )
    return out


def is_refusal(gen: Generated) -> bool:
    """A pipeline refusal, or the model saying it found no basis."""
    return gen.refusal is not None or gen.text.strip().upper().startswith(
        "KHÔNG TÌM THẤY QUY ĐỊNH"
    )


def respond(
    gen: Generated, today: date, trace_id: str, known: Collection[str] | None = None
) -> AskResponse:
    as_of = gen.period[0] if gen.period else today
    until = gen.period[1] if gen.period and gen.period[1] != gen.period[0] else None
    refused = is_refusal(gen)
    return AskResponse(
        answer=MESSAGES.get(gen.refusal, MESSAGES[None]) if refused else gen.text,
        as_of_used=as_of,
        as_of_until=until,
        intent=gen.query.intent if gen.query else None,
        citations=[] if refused else citations(gen, known),  # US-05 AC3
        structured=(
            None if refused or not gen.records else [asdict(r) for r in gen.records]
        ),
        confidence="low" if refused or gen.confidence == "low" else "high",
        trace_id=trace_id,
    )
