"""The agent loop of SPEC §17.4 as an explicit state machine (decision 0005):
PLAN (model call) → ACT (run its tool calls) → … → `finish` → CHECK (guard and
verify) → DONE, or FALLBACK to the fast path. One function per state, so a
LangGraph port maps state → node.

Budgets (8 tool calls, 30k tokens, 45 s) are checked before acting; when one
step or little time is left the model is made to call `finish`, and a bad
`finish` still never reaches the user. Numbers in the result table come from
records, not from the model."""

import json
import logging
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import date
from enum import Enum
from typing import Any

import openai
from pydantic import ValidationError

from luatgt.agent import prompts
from luatgt.agent.envelope import Envelope, error
from luatgt.agent.guard import (
    Evidence,
    check_finish,
    citation_ids,
    counted_changes,
    finish_records,
    missing_periods,
    row_names,
    row_view,
    total_day,
    unlike_rows,
    version_problems,
    with_row_lines,
    with_total_points,
    with_uncovered,
    with_versions,
)
from luatgt.agent.tools import (
    FinishArgs,
    ToolContext,
    _hint,
    agent_tools,
    call,
    violation_id,
    whole_corpus,
)
from luatgt.generation.accident import with_criminal_note
from luatgt.generation.generate import Generated
from luatgt.generation.verify import Check
from luatgt.llm import ToolCall, ToolChatModel, ToolReply
from luatgt.retrieval.temporal import has_date

log = logging.getLogger(__name__)
FORCE_FINISH: dict[str, Any] = {"type": "function", "function": {"name": "finish"}}
RETRYABLE = (
    openai.RateLimitError,
    openai.APITimeoutError,
    openai.APIConnectionError,
    openai.InternalServerError,
)
BACKOFF = (1.0, 2.0)  # seconds before retry 1 and 2
LLM_TIMEOUT = 30.0  # one model call, at most
CHARS_PER_TOKEN = 3  # rough size of Vietnamese JSON text, for the pre-check
STUCK_AT = 3  # identical calls that end the run (OpenHands counts 3-4)
MAX_REJECTED = 2
MAX_NUDGES = 1
PREFILL_ID = "call_resolve_date"

Fallback = Callable[[str, date, date | None], Generated]
OnEvent = Callable[["Step"], None]


class State(Enum):
    PLAN = "plan"
    ACT = "act"
    CHECK = "check"
    DONE = "done"
    FALLBACK = "fallback"


@dataclass(frozen=True)
class Budget:
    steps: int = 8
    tokens: int = 30_000
    seconds: float = 45.0
    finish_margin_s: float = 10.0  # less time left → the next call must finish


@dataclass(frozen=True)
class Step:
    index: int
    kind: str  # llm | tool | check | fallback
    name: str
    args: Any
    status: str
    started: float  # seconds since the run started
    ended: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    forced: bool = False


@dataclass
class AgentResult:
    status: str  # answer | refusal | fallback
    text: str
    rows: list[dict[str, Any]]
    total: dict[str, Any] | None
    citations: list[str]
    steps: list[Step]
    tool_steps: int
    usage: dict[str, int]
    timings: dict[str, float]
    fallback_reason: str | None
    fallback: Generated | None
    messages: list[dict[str, Any]]
    period: tuple[date, date] | None = None  # the applied date or period
    prompt_version: str = prompts.PROMPT_VERSION
    summary: str = ""  # the prose alone; `text` adds the rows it leaves out


class _Stop(Exception):
    """End the run on the fast path, for `reason`."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass
class _Run:
    question: str
    current: date
    as_of: date | None
    on_event: OnEvent | None
    started: float
    messages: list[dict[str, Any]]
    ctx: ToolContext
    fallback: Fallback
    period: tuple[date, date] | None = None
    comparison: bool = False
    steps: list[Step] = field(default_factory=list)
    evidence: Evidence = field(default_factory=Evidence)
    usage: dict[str, int] = field(
        default_factory=lambda: {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "cached_tokens": 0,
            "llm_calls": 0,
        }
    )
    tool_steps: int = 0
    pending: tuple[ToolCall, ...] = ()
    finish: tuple[ToolCall, FinishArgs] | None = None
    force_next: bool = False
    rejected: int = 0
    gaps_told: bool = False
    kept: tuple[ToolCall, FinishArgs] | None = None  # accepted, then a reminder
    nudges: int = 0
    last_prompt: int = 0
    last_cached: int = 0  # cached prompt tokens of the last call
    unsent_chars: int = 0  # text added since the last model call
    seen_calls: Counter[str] = field(default_factory=Counter)
    first_result: dict[str, Envelope] = field(default_factory=dict)
    estimated: int = 0  # tokens of replies whose server reported no usage
    last_forced: bool = False


_KEEP_EMPTY = {"candidates", "results"}  # an empty list here means "no match"
_REDUNDANT = {"provision_id"}  # a candidate's result_id already names it


def _strip(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            k: _strip(v)
            for k, v in value.items()
            if v is not None
            and (v != [] or k in _KEEP_EMPTY)
            and not (k in _REDUNDANT and "result_id" in value)
        }
    if isinstance(value, list):
        return [_strip(v) for v in value]
    return value


def compact(env: Envelope) -> str:
    """What the model sees of a tool result (survey: high-signal fields only):
    no nulls, no indentation, no provenance (each item carries its citation and
    dates). The full envelope stays in `Evidence` for the guard."""
    body = {"status": env.status, "data": env.data, "hint": env.hint}
    return json.dumps(_strip(body), ensure_ascii=False, separators=(",", ":"))


def _detail(exc: BaseException) -> str:
    return f"{type(exc).__name__}: {str(exc)[:200]}"


def _args(raw: str) -> tuple[dict[str, Any] | None, str]:
    """Parsed arguments with strict-mode nulls dropped (null = the default),
    and a canonical key for spotting repeated calls."""
    try:
        parsed = json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, RecursionError):
        return None, raw
    if not isinstance(parsed, dict):
        return None, raw
    clean = {k: v for k, v in parsed.items() if v is not None}
    return clean, json.dumps(clean, sort_keys=True, ensure_ascii=False)


def _assistant(reply: ToolReply) -> dict[str, Any]:
    msg: dict[str, Any] = {"role": "assistant", "content": reply.content}
    if not reply.tool_calls:  # the API refuses a null content without tool calls
        msg["content"] = reply.content or "(không có nội dung)"
    else:
        msg["tool_calls"] = [
            {
                "id": c.id,
                "type": "function",
                "function": {"name": c.name, "arguments": c.arguments},
            }
            for c in reply.tool_calls
        ]
    return msg


class Agent:
    def __init__(
        self,
        ctx: ToolContext,
        driver: ToolChatModel,
        fallback: Fallback,
        *,
        writer: ToolChatModel | None = None,
        budget: Budget = Budget(),
        prefill_date: bool = True,
        force_finish: bool = True,  # False: step 6 ablation, never force `finish`
        strict: bool = True,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self.ctx = ctx
        self.driver = driver
        self.writer = writer
        self.fallback = fallback
        self.budget = budget
        self.prefill_date = prefill_date
        self.force_finish = force_finish
        self.tools = agent_tools(strict)
        self.clock = clock
        self.sleep = sleep

    # -- run ---------------------------------------------------------------

    def run(
        self,
        messages: Sequence[Mapping[str, Any]],
        current: date,
        as_of: date | None = None,
        on_event: OnEvent | None = None,
        fallback: Fallback | None = None,
        comparison: bool = False,
    ) -> AgentResult:
        """`on_event` gets each step: a tool step first with status "running"
        (not kept in the result), then ended. `fallback` replaces the agent's
        own for this run (the API passes the query it already understood).
        `comparison`: the router read a comparison over time (US-03)."""
        question = next(
            (str(m.get("content") or "") for m in reversed(messages)
             if m.get("role") == "user"),
            "",
        )  # fmt: skip
        run = _Run(
            question, current, as_of, on_event, self.clock(),
            self._opening(messages, current, as_of),
            replace(self.ctx, current=current), fallback or self.fallback,
            (as_of, as_of) if as_of is not None else None,
            comparison and as_of is None,
        )  # fmt: skip
        run.unsent_chars = sum(
            len(json.dumps(m, ensure_ascii=False)) for m in run.messages
        )
        run.unsent_chars += len(json.dumps(self.tools, ensure_ascii=False))
        state = State.PLAN
        try:
            if self.prefill_date:
                self._prefill(run)
            while state is not State.DONE:
                state = {
                    State.PLAN: self._plan,
                    State.ACT: self._act,
                    State.CHECK: self._check,
                }[state](run)
        except _Stop as stop:
            if run.kept is not None:  # it had passed every check already
                run.finish = run.kept
                return self._result(run)
            return self._fall_back(run, stop.reason)
        return self._result(run)

    def _opening(
        self, messages: Sequence[Mapping[str, Any]], current: date, as_of: date | None
    ) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = [{"role": "system", "content": prompts.SYSTEM}]
        out += [dict(m) for m in messages]
        note = f"Hôm nay: {current.isoformat()}."
        if as_of is not None:
            note += f" Ngày áp dụng người hỏi chọn: {as_of.isoformat()}."
        for m in reversed(out):  # dynamic text goes last: the prefix stays cached
            if m.get("role") == "user":
                m["content"] = f"{m.get('content') or ''}\n\n({note})"
                break
        return out

    # -- events ------------------------------------------------------------

    def _now(self, run: _Run) -> float:
        return self.clock() - run.started

    def _left(self, run: _Run) -> float:
        return self.budget.seconds - self._now(run)

    def _emit(self, run: _Run, kind: str, name: str, args: Any, status: str,
              started: float, **extra: Any) -> None:  # fmt: skip
        step = Step(
            len(run.steps), kind, name, args, status, started, self._now(run), **extra
        )
        run.steps.append(step)
        if run.on_event is not None:
            run.on_event(step)

    def _announce(self, run: _Run, name: str, args: Any, started: float) -> None:
        """A tool is about to run (SSE `step_start`); the ended step follows
        with the same index."""
        if run.on_event is not None:
            run.on_event(Step(len(run.steps), "tool", name, args, "running",
                              started, started))  # fmt: skip

    def _tool(self, run: _Run, name: str, args: Any) -> Envelope:
        env = call(run.ctx, name, args)
        if name == "resolve_date" and run.comparison and not has_date(run.question):
            env = whole_corpus(run.ctx, env)
        if name == "resolve_date" and env.status == "ok" and run.period is None:
            run.period = (
                date.fromisoformat(env.data["from"]),
                date.fromisoformat(env.data["to"]),
            )
        return env

    # -- states ------------------------------------------------------------

    def _prefill(self, run: _Run) -> None:
        """`resolve_date` in code before the first model call: every question
        needs it, so it costs no model round trip and no step."""
        started = self._now(run)
        args = {"question": run.question[:2000] or "?"}
        self._announce(run, "resolve_date", args, started)
        env = self._tool(run, "resolve_date", args)
        run.evidence.add("resolve_date", env)
        reply = ToolReply(
            None,
            (
                ToolCall(
                    PREFILL_ID, "resolve_date", json.dumps(args, ensure_ascii=False)
                ),
            ),
        )
        run.messages.append(_assistant(reply))
        self._tool_message(run, PREFILL_ID, compact(env))
        self._emit(run, "tool", "resolve_date", args, env.status, started)

    def _plan(self, run: _Run) -> State:
        if run.tool_steps >= self.budget.steps:
            raise _Stop("steps")
        if self._left(run) <= 0:
            raise _Stop("time")
        forced = self.force_finish and (
            run.force_next
            or self.budget.steps - run.tool_steps <= 1
            or self._left(run) < self.budget.finish_margin_s
        )
        reply = self._model(
            run, self.driver, FORCE_FINISH if forced else "auto", forced
        )
        run.messages.append(_assistant(reply))
        if not reply.tool_calls:
            run.nudges += 1
            if run.nudges > MAX_NUDGES:
                raise _Stop("format")
            run.messages.append({"role": "user", "content": prompts.NUDGE})
            run.unsent_chars += len(prompts.NUDGE)
            return State.PLAN
        run.pending = reply.tool_calls
        return State.ACT

    def _model(self, run: _Run, model: ToolChatModel, tool_choice: Any,
               forced: bool) -> ToolReply:  # fmt: skip
        """One model call with retries on transient errors, inside the budget."""
        used = self._used(run)
        new = run.unsent_chars // CHARS_PER_TOKEN
        estimate = run.last_prompt + new  # the whole next prompt
        # a cache that served the last prompt serves it again: only the new
        # text is billed in full (§17.4, Q8 A)
        billed = new if run.last_cached > 0 else estimate
        if used + billed > self.budget.tokens:
            raise _Stop("tokens")
        for attempt in range(len(BACKOFF) + 1):
            left = self._left(run)
            if left <= 0:
                raise _Stop("llm_error" if attempt else "time")
            started = self._now(run)
            try:
                reply = model.chat_tools(
                    run.messages, self.tools, tool_choice=tool_choice,
                    timeout=min(LLM_TIMEOUT, left),
                )  # fmt: skip
            except RETRYABLE as exc:
                last = attempt == len(BACKOFF)
                wait = 0.0 if last else BACKOFF[attempt]
                if not last and self._left(run) - wait <= 0:
                    last = True
                self._emit(run, "llm", model.name, _detail(exc),
                           "error" if last else "retry", started, forced=forced)  # fmt: skip
                if last:
                    raise _Stop("llm_error") from exc
                self.sleep(wait)
                continue
            except openai.OpenAIError as exc:  # MalformedReply included
                log.warning("model call failed: %s", _detail(exc))
                self._emit(run, "llm", model.name, _detail(exc), "error",
                           started, forced=forced)  # fmt: skip
                raise _Stop("llm_error") from exc
            run.usage["prompt_tokens"] += reply.prompt_tokens
            run.usage["completion_tokens"] += reply.completion_tokens
            run.usage["cached_tokens"] += reply.cached_tokens
            run.usage["llm_calls"] += 1
            run.last_forced = forced
            written = len(reply.content or "") + sum(
                len(c.arguments) for c in reply.tool_calls
            )
            if reply.prompt_tokens == 0:
                # a server that reports no usage still spends the budget
                run.estimated += estimate + written // CHARS_PER_TOKEN
            run.last_prompt = reply.prompt_tokens or estimate
            run.last_cached = reply.cached_tokens
            run.unsent_chars = written
            self._emit(run, "llm", model.name, None, "ok", started,
                       prompt_tokens=reply.prompt_tokens,
                       completion_tokens=reply.completion_tokens, forced=forced)  # fmt: skip
            if self._used(run) > self.budget.tokens:
                raise _Stop("tokens")
            return reply
        raise _Stop("llm_error")  # unreachable: the last attempt raises

    def _used(self, run: _Run) -> int:
        """Tokens billed in full so far: cached prompt tokens do not count
        (§17.4, Q8 A); calls with no reported usage count their estimate."""
        u = run.usage
        uncached = u["prompt_tokens"] - u["cached_tokens"]
        return uncached + u["completion_tokens"] + run.estimated

    def _tool_message(self, run: _Run, call_id: str, content: str) -> None:
        run.messages.append(
            {"role": "tool", "tool_call_id": call_id, "content": content}
        )
        run.unsent_chars += len(content)

    def _act(self, run: _Run) -> State:
        calls, run.pending = run.pending, ()
        if run.tool_steps + len(calls) > self.budget.steps:
            # Pydantic AI's rule: a batch that would cross the budget runs none
            for c in calls:
                self._tool_message(
                    run,
                    c.id,
                    compact(error("không chạy: hết lượt công cụ; hãy gọi finish")),
                )
            # already forced and still over: asking again would loop until the
            # tokens or the time run out
            if run.tool_steps >= self.budget.steps or run.last_forced:
                raise _Stop("steps")
            run.force_next = True
            return State.PLAN
        for c in calls:
            run.tool_steps += 1
            started = self._now(run)
            if c.name == "finish":
                self._take_finish(run, c, started)
                continue
            parsed, key = _args(c.arguments)
            run.seen_calls[f"{c.name}|{key}"] += 1
            repeats = run.seen_calls[f"{c.name}|{key}"]
            if repeats >= STUCK_AT:
                self._tool_message(run, c.id, compact(error("đã gọi y hệt nhiều lần")))
                self._emit(run, "tool", c.name, parsed, "stuck", started)
                raise _Stop("stuck")
            if repeats == 2 and f"{c.name}|{key}" in run.first_result:
                env = run.first_result[f"{c.name}|{key}"]
                note = "đã gọi y hệt; kết quả như lần trước: "
                self._tool_message(run, c.id, note + compact(env))
                self._emit(run, "tool", c.name, parsed, "repeat", started)
                continue
            self._announce(run, c.name, parsed, started)
            env = self._tool(run, c.name, parsed if parsed is not None else c.arguments)
            run.first_result.setdefault(f"{c.name}|{key}", env)
            run.evidence.add(c.name, env)
            self._tool_message(run, c.id, compact(env))
            self._emit(run, "tool", c.name, parsed, env.status, started)
        return State.CHECK if run.finish else State.PLAN

    def _take_finish(self, run: _Run, c: ToolCall, started: float) -> None:
        if run.finish is not None:  # one finish per reply; later ones are ignored
            self._tool_message(run, c.id, compact(error("chỉ một finish mỗi lượt")))
            return
        parsed, _ = _args(c.arguments)
        if parsed is None:
            env = error("arguments must be a JSON object")
        else:
            try:
                run.finish = (c, FinishArgs.model_validate(parsed))
                return
            except ValidationError as exc:
                env = error(_hint(exc))
        self._tool_message(run, c.id, compact(env))
        self._emit(run, "tool", "finish", parsed, "error", started)

    def _check(self, run: _Run) -> State:
        assert run.finish is not None
        c, args = run.finish
        run.finish = None
        if self.writer is not None:  # every finish, retries too (§17.4 hybrid)
            c, args = self._rewrite(run, c, args)
        started = self._now(run)
        span = self._span(run) if args.type == "answer" else None
        check = check_finish(run.ctx, args, run.evidence, run.question)
        if span is not None and (counted := counted_changes(args.text)):
            check = Check(False, (*check.problems, *counted))
        if span is not None and (unlike := unlike_rows(args, run.evidence)):
            check = Check(False, (*check.problems, *unlike))
            run.gaps_told = True  # it says what to do about that period
        if check.ok and span is not None:
            full = with_versions(run.ctx, args, *span)
            records = finish_records(run.ctx, full)
            if len(full.rows) == len(args.rows):
                pass
            elif wrong := version_problems(args.text, records):
                check = Check(False, (*wrong, self._shown(run, args, full)))
            else:
                args = full
        if check.ok and (gaps := self._gaps(run, args)):
            run.gaps_told = True
            run.kept = (c, args)
            self._tool_message(run, c.id, gaps)
            self._emit(run, "check", "finish", args.model_dump(), "gaps", started)
            return State.PLAN
        if check.ok:
            self._tool_message(run, c.id, json.dumps({"status": "ok"}))
            self._emit(run, "check", "finish", args.model_dump(), "ok", started)
            run.finish = (c, args)
            return State.DONE
        run.rejected += 1
        problems = "\n".join(f"- {p}" for p in check.problems)
        self._tool_message(run, c.id, "finish bị từ chối:\n" + problems)
        self._emit(run, "check", "finish", args.model_dump(), "rejected", started)
        if run.rejected >= MAX_REJECTED or run.tool_steps >= self.budget.steps:
            raise _Stop("rejected")
        return State.PLAN

    def _span(self, run: _Run) -> tuple[date, date] | None:
        """The days a comparison over time must cover, inside the records."""
        if not run.comparison or run.period is None or not run.ctx.records:
            return None
        first = max(run.period[0], min(r.valid_from for r in run.ctx.records))
        last = min(run.period[1], run.current)
        return (first, last) if first < last else None

    def _shown(self, run: _Run, args: FinishArgs, full: FinishArgs) -> str:
        """The versions the model did not look up, now shown to it: from here on
        it may use them as a tool result."""
        new = [
            r for r in finish_records(run.ctx, full) if violation_id(r) not in args.rows
        ]
        run.evidence.result_ids |= {violation_id(r) for r in new}
        return "cùng quy định đó còn các thời kỳ khác, thêm vào rows và sửa text: " + (
            "; ".join(
                f"{violation_id(r)} phạt {r.fine_min} đến {r.fine_max} đồng, áp dụng từ "
                f"{r.valid_from} đến {r.valid_to or 'nay'}"
                for r in new
            )
        )

    def _gaps(self, run: _Run, args: FinishArgs) -> str:
        """What to look up when the rows of a comparison leave a period out
        (US-03 AC1), or "". Said once: the act may not have been fined then,
        and there must be steps left for a lookup and a new `finish`."""
        span = self._span(run)
        if (
            span is None or run.gaps_told or args.type != "answer"
            or run.tool_steps + 2 > self.budget.steps
        ):  # fmt: skip
            return ""
        gaps = missing_periods(finish_records(run.ctx, args), *span)
        if not gaps:
            return ""
        spans = "; ".join(
            f"{a} đến {b} (tra lookup_violation với as_of {a})" for a, b in gaps
        )
        return (
            f"chưa xong: rows còn thiếu thời kỳ {spans}. Có quy định cho đúng hành "
            "vi này thì thêm result_id vào rows rồi finish lại; không có thì finish như "
            "cũ, không thay bằng hành vi khác, và nói rõ là dữ liệu không ghi mức phạt "
            "cho hành vi này ở thời kỳ đó."
        )

    def _rewrite(
        self, run: _Run, c: ToolCall, args: FinishArgs
    ) -> tuple[ToolCall, FinishArgs]:
        """Hybrid (§17.4): the writer model writes the final `finish` from the
        same transcript; the driver's draft is answered and set aside."""
        assert self.writer is not None
        self._tool_message(
            run, c.id, json.dumps({"status": "ok", "note": "đang hoàn thiện"})
        )
        reply = self._model(run, self.writer, FORCE_FINISH, True)
        run.messages.append(_assistant(reply))
        finishes = [t for t in reply.tool_calls if t.name == "finish"]
        for t in reply.tool_calls:
            if t is not (finishes[0] if finishes else None):
                self._tool_message(
                    run, t.id, compact(error("chỉ finish được chấp nhận"))
                )
        if not finishes:
            raise _Stop("format")
        parsed, _ = _args(finishes[0].arguments)
        try:
            return finishes[0], FinishArgs.model_validate(parsed or {})
        except ValidationError as exc:
            self._tool_message(run, finishes[0].id, compact(error(_hint(exc))))
            raise _Stop("format") from exc

    # -- results -----------------------------------------------------------

    def _usage_timings(self, run: _Run) -> dict[str, float]:
        return {"total": round(self._now(run), 3)}

    def _result(self, run: _Run) -> AgentResult:
        assert run.finish is not None
        _, args = run.finish
        records = finish_records(run.ctx, args)
        names = row_names(args)
        total = None
        day = total_day(records)
        if records and day is not None:
            env = call(run.ctx, "compute_total_fine",
                       {"result_ids": list(dict.fromkeys(args.rows)), "as_of": day.isoformat()})  # fmt: skip
            if env.status == "ok":
                total = {k: env.data[k] for k in ("fine_min", "fine_max", "points",
                                                  "suspensions", "other_penalties")}  # fmt: skip
        text = args.text
        if args.type == "answer" and total is not None and len(records) > 1:
            text = with_total_points(text, total["fine_max"], total["points"])
        full = with_row_lines(text, records, names) if args.type == "answer" else text
        if args.type == "answer" and (span := self._span(run)) is not None:
            text, full = (
                with_uncovered(t, records, *span, run.current) for t in (text, full)
            )
        if args.type == "answer":
            text, full = (with_criminal_note(t, run.question) for t in (text, full))
        return AgentResult(
            status=args.type, text=full, summary=text, rows=[row_view(r, names.get(violation_id(r))) for r in records],
            total=total, citations=citation_ids(args.citations)[0], steps=run.steps,
            tool_steps=run.tool_steps, usage=dict(run.usage),
            timings=self._usage_timings(run), fallback_reason=None, fallback=None,
            messages=run.messages, period=run.period,
        )  # fmt: skip

    def _fall_back(self, run: _Run, reason: str) -> AgentResult:
        started = self._now(run)
        try:
            gen = run.fallback(run.question, run.current, run.as_of)
        except Exception:  # traced, then propagated: never a made-up answer
            self._emit(run, "fallback", reason, None, "error", started)
            raise
        self._emit(run, "fallback", reason, None, "ok", started)
        return AgentResult(
            status="fallback", text=gen.text, rows=[], total=None, citations=[],
            steps=run.steps, tool_steps=run.tool_steps, usage=dict(run.usage),
            timings=self._usage_timings(run), fallback_reason=reason, fallback=gen,
            messages=run.messages, period=run.period,
        )  # fmt: skip


__all__ = ["Agent", "AgentResult", "Budget", "State", "Step"]
