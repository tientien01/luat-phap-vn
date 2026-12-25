"""The agent path of the API (SPEC §9, §17.2, §17.4): `POST /api/agent`'s
request, the agent response shape shared with routed `/api/ask` answers,
citation cards from the agent's evidence, and SSE step events."""

import re
from collections.abc import Collection, Sequence
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from luatgt.agent.loop import AgentResult, Step
from luatgt.agent.tools import ToolContext, violation_id
from luatgt.api.answers import AskResponse, Citation, is_refusal, respond
from luatgt.generation.generate import Generated
from luatgt.generation.numbers import parse_amounts
from luatgt.generation.prompts import cite
from luatgt.ingest.index import doc_label

# §17.4: a fallback answer says the question was complex and may be incomplete
FALLBACK_NOTE = (
    "Câu hỏi này khá phức tạp nên hệ thống trả lời theo cách rút gọn; "
    "câu trả lời có thể chưa đầy đủ."
)
_DOC_ID = re.compile(r"^([^/]+)/")


class AgentMessage(BaseModel):
    # M9a: one user turn; client-written assistant turns (and so planted
    # tool results) wait for M9b's history design
    role: Literal["user"]
    content: str = Field(min_length=1, max_length=1000)

    @field_validator("content")
    @classmethod
    def _text(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("content is blank")
        if "\0" in v:
            raise ValueError("content contains a NUL character")
        return v.strip()


class AgentRequest(BaseModel):
    messages: list[AgentMessage] = Field(min_length=1, max_length=1)
    stream: bool = False

    @field_validator("stream", mode="before")
    @classmethod
    def _bool(cls, v: object) -> object:
        if not isinstance(v, bool):  # no "off", 0, "false"
            raise ValueError("stream must be a boolean")  # noqa: TRY004 (pydantic wants ValueError)
        return v


class AgentStep(BaseModel):
    tool: str
    args: Any
    status: str
    ms: int


class AgentResponse(AskResponse):
    route: Literal["agent", "fallback"]
    summary: str  # what the UI shows; `answer` adds the rows it leaves out
    rows: list[dict[str, Any]] = Field(default_factory=list)
    total: dict[str, Any] | None = None
    steps: list[AgentStep] = Field(default_factory=list)
    fallback_reason: str | None = None


def _ms(step: Step) -> int:
    return round((step.ended - step.started) * 1000)


def tool_steps(steps: Sequence[Step]) -> list[AgentStep]:
    """The tool calls of a run; model calls and checks stay in the trace."""
    return [
        AgentStep(tool=s.name, args=s.args, status=s.status, ms=_ms(s))
        for s in steps
        if s.kind == "tool" and s.status != "running"
    ]


def step_event(step: Step) -> tuple[str, dict[str, Any]] | None:
    """SSE `step_start` / `step_end` for a tool step; None for the rest."""
    if step.kind != "tool":
        return None
    if step.status == "running":
        return "step_start", {"index": step.index, "tool": step.name, "args": step.args}
    return "step_end", {
        "index": step.index,
        "tool": step.name,
        "status": step.status,
        "ms": _ms(step),
        "forced": step.forced,
    }


def _related(a: str, b: str) -> bool:
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


def _overlaps(
    valid_from: date, valid_to: date | None, period: tuple[date, date]
) -> bool:
    return valid_from <= period[1] and (valid_to is None or valid_to >= period[0])


def agent_citations(
    ctx: ToolContext,
    ids: Sequence[str],
    period: tuple[date, date] | None,
    rows: Collection[str] = (),
) -> list[Citation]:
    """A card for each cited id backed by a violation record (the ones the
    answer shows as rows, by result_id: one card per version of the provision;
    else one valid in the period), else by the provision's latest version; none
    for an id outside the corpus or with neither."""
    out: list[Citation] = []
    for pid in dict.fromkeys(ids):
        if ctx.corpus_ids and pid not in ctx.corpus_ids:
            continue
        found = [r for r in ctx.records if _related(pid, r.provision_id)]
        if period is not None:
            found.sort(key=lambda r: not _overlaps(r.valid_from, r.valid_to, period))
        found.sort(key=lambda r: violation_id(r) not in rows)
        if found:
            own = [
                r for r in found if r.provision_id == pid and violation_id(r) in rows
            ]
            versions_shown = {r.valid_from: r for r in own or found[:1]}
            out += [Citation(
                provision_id=pid, document_title=doc_label(r.document_id),
                path=cite(pid), content=r.behavior_text,
                valid_from=r.valid_from, valid_to=r.valid_to,
            ) for _, r in sorted(versions_shown.items())]  # fmt: skip
            continue
        versions = ctx.history(pid) or []
        if versions and (m := _DOC_ID.match(pid)):
            v = versions[-1]
            out.append(Citation(
                provision_id=pid, document_title=doc_label(m.group(1)),
                path=cite(pid), content=str(v.get("content") or ""),
                valid_from=v.get("valid_from"), valid_to=v.get("valid_to"),
            ))  # fmt: skip
    return out


def fast_response(
    gen: Generated,
    today: date,
    trace_id: str,
    known: Collection[str] | None,
    reason: str,
    note: bool = False,
    steps: Sequence[Step] = (),
) -> AgentResponse:
    """A fast-path answer in the agent shape: the agent was off, warming up
    or fell back (`note`: the §17.4 line in front of the answer; not on a
    refusal, which is complete as it is)."""
    base = respond(gen, today, trace_id, known)
    note = note and not is_refusal(gen)
    answer = f"{FALLBACK_NOTE}\n\n{base.answer}" if note else base.answer
    return AgentResponse(
        **base.model_dump(exclude={"answer"}),
        answer=answer,
        summary=answer,
        route="fallback",
        fallback_reason=reason,
        steps=tool_steps(steps),
    )


def _stated_total(result: AgentResult) -> dict[str, Any] | None:
    """The computed total, only when the prose gives it: with a violation
    that has no match the rows found still have a sum, but it is not the
    user's total (US-10 AC3)."""
    if result.total is None or result.status != "answer":
        return None
    stated = parse_amounts(result.summary or result.text).vnd
    return result.total if result.total["fine_max"] in stated else None


def agent_response(
    result: AgentResult,
    ctx: ToolContext,
    today: date,
    trace_id: str,
    known: Collection[str] | None,
    intent: str | None,
) -> AgentResponse:
    if result.status == "fallback":
        assert result.fallback is not None and result.fallback_reason is not None
        return fast_response(
            result.fallback, today, trace_id, known, result.fallback_reason,
            note=True, steps=result.steps,
        )  # fmt: skip
    period = result.period
    refused = result.status == "refusal"
    shown = {row["result_id"] for row in result.rows}
    # every row opens its source (US-10 AC2), also one the model did not cite
    cited = [*result.citations, *(row["provision_id"] for row in result.rows)]
    return AgentResponse(
        answer=result.text,
        summary=result.summary or result.text,
        as_of_used=period[0] if period else today,
        as_of_until=period[1] if period and period[1] != period[0] else None,
        intent=intent,
        citations=[] if refused else agent_citations(ctx, cited, period, shown),
        structured=None,
        confidence="low" if refused else "high",
        trace_id=trace_id,
        route="agent",
        rows=result.rows,
        total=_stated_total(result),
        steps=tool_steps(result.steps),
    )
