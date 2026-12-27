"""Shared fixtures for the M9a step 4 agent loop tests (not a test module).

Source: docs/plans/completed/m9a-agent-mcp.md "Step 4 detail" (Design, Interface)
and docs/product/agent.md sections 17.3 and 17.4. Everything is in memory: the
tools' real `call()` runs over fake records and a fake match/search/history;
the LLM is `FakeToolChat`; the clock and `sleep` are fakes. No network.
"""

import copy
import itertools
import json
from collections.abc import Callable, Sequence
from datetime import date
from typing import Any

import httpx
import openai

from luatgt.agent.loop import Agent, AgentResult, Budget
from luatgt.agent.tools import ToolContext
from luatgt.generation.citations import REFUSAL
from luatgt.generation.generate import Generated
from luatgt.ingest.extract import Violation
from luatgt.ingest.index import Chunk
from luatgt.llm import FakeToolChat, ToolCall, ToolReply

D168 = "168/2024/NĐ-CP"
D100 = "100/2019/NĐ-CP"
CURRENT = date(2026, 6, 1)
QUESTION = "Vượt đèn đỏ và chạy quá tốc độ bị phạt bao nhiêu?"
FORCED = {"type": "function", "function": {"name": "finish"}}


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


def rid(r: Violation) -> str:
    return f"viol:{r.provision_id}@{r.valid_from.isoformat()}:{r.vehicle_type or 'any'}"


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
OLD_LIGHT = violation(
    f"{D100}#D5.K1.a",
    behavior_text="Không chấp hành hiệu lệnh của đèn tín hiệu giao thông",
    fine_min=400_000,
    fine_max=600_000,
    valid_from=date(2020, 1, 1),
    valid_to=date(2025, 1, 1),
)
RECORDS = (CAR_LIGHT, CAR_SPEED, OLD_LIGHT)
LIGHT_ID, SPEED_ID, OLD_ID = rid(CAR_LIGHT), rid(CAR_SPEED), rid(OLD_LIGHT)
LIGHT_PID, SPEED_PID, OLD_PID = (
    CAR_LIGHT.provision_id,
    CAR_SPEED.provision_id,
    OLD_LIGHT.provision_id,
)
PID_B = f"{D168}#D6.K3.c"  # in the corpus; only ever the second id of a chunk
CORPUS = {LIGHT_PID, SPEED_PID, OLD_PID, PID_B}

LOOK_LIGHT = {"behaviors": ["đèn tín hiệu giao thông"], "as_of": "2025-06-01"}
LOOK_SPEED = {"behaviors": ["quá tốc độ"], "as_of": "2025-06-01"}
LOOK_OLD = {"behaviors": ["đèn tín hiệu giao thông"], "as_of": "2021-06-01"}

C_LIGHT = f"điểm a khoản 2 Điều 6 Nghị định {D168}"
C_SPEED = f"điểm b khoản 3 Điều 6 Nghị định {D168}"
C_OLD = f"điểm a khoản 1 Điều 5 Nghị định {D100}"
TEXT_LIGHT = f"Phạt tiền từ 800.000 đồng đến 1.000.000 đồng theo {C_LIGHT}."
TEXT_LIGHT_BAD = f"Phạt tiền từ 5.000.000 đồng đến 6.000.000 đồng theo {C_LIGHT}."
TEXT_TOTAL = (
    f"Tổng mức phạt từ 2.800.000 đồng đến 4.000.000 đồng, trừ 4 điểm, "
    f"theo {C_LIGHT} và {C_SPEED}."
)
TEXT_TWO_PERIODS = (
    f"Trước năm 2025: phạt từ 400.000 đồng đến 600.000 đồng theo {C_OLD}. "
    f"Từ năm 2025: phạt từ 800.000 đồng đến 1.000.000 đồng theo {C_LIGHT}."
)
TEXT_TWO_PERIODS_SUM = (  # a total across two periods: no source backs it
    f"Tổng cộng từ 1.200.000 đồng đến 1.600.000 đồng theo {C_OLD} và {C_LIGHT}."
)
TEXT_REFUSAL = f"{REFUSAL} về hành vi này trong dữ liệu."
TEXT_REFUSAL_BAD = f"{REFUSAL}. Mức phạt thường là 5.000.000 đồng."
FAST_PATH_TEXT = "câu trả lời của đường nhanh"


def fake_history(pid: str) -> list[dict[str, Any]] | None:
    return None


def _tokens(text: str) -> set[str]:
    return set(text.lower().split())


class Spy:
    """Counts backend calls; `fail_first_match` makes the first match raise."""

    def __init__(self, fail_first_match: bool = False) -> None:
        self.match_calls: list[str] = []
        self.search_calls: list[str] = []
        self.fail_first_match = fail_first_match

    def match(
        self, text: str, records: Any, limit: int
    ) -> list[tuple[Violation, float]]:
        self.match_calls.append(text)
        if self.fail_first_match and len(self.match_calls) == 1:
            raise RuntimeError("backend down")
        want = _tokens(text)
        scored = [
            (r, len(want & _tokens(r.behavior_text)) / len(want)) for r in records
        ]
        scored = [(r, s) for r, s in scored if s > 0]
        return sorted(scored, key=lambda p: -p[1])[:limit]

    def search(
        self, query: str, period: Any, vehicle: str | None, limit: int
    ) -> list[tuple[Chunk, float]]:
        self.search_calls.append(query)
        chunk = Chunk(
            id=LIGHT_PID,
            text=CAR_LIGHT.behavior_text,
            document_id=D168,
            provision_ids=(LIGHT_PID,),
            valid_from=date(2025, 1, 1),
            valid_to=None,
        )
        return [(chunk, 0.9)]


def make_ctx(spy: Spy | None = None, **overrides: Any) -> ToolContext:
    spy = spy or Spy()
    fields: dict[str, Any] = {
        "records": RECORDS,
        "history": fake_history,
        "earliest": date(2013, 7, 1),
        "current": CURRENT,
        "match": spy.match,
        "search": spy.search,
        "source_urls": {D168: "https://example.test/168"},
        "corpus_ids": CORPUS,
    }
    fields.update(overrides)
    return ToolContext(**fields)


# --- scripted replies ----------------------------------------------------------

_ids = itertools.count(1)


def tcall(
    name: str, args: dict[str, Any] | str, call_id: str | None = None
) -> ToolCall:
    raw = args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)
    return ToolCall(call_id or f"call_{next(_ids)}", name, raw)


def reply(
    *calls: ToolCall,
    content: str | None = None,
    pt: int = 1000,
    ct: int = 50,
    cached: int = 0,
) -> ToolReply:
    return ToolReply(content, tuple(calls), pt, ct, cached)


def look(args: dict[str, Any] = LOOK_LIGHT, **kw: Any) -> ToolReply:
    return reply(tcall("lookup_violation", args), **kw)


def search(n: int) -> ToolReply:
    return reply(tcall("search_provisions", {"query": f"truy vấn {n}", **AS_OF}))


AS_OF = {"as_of": "2025-06-01"}


def fin(
    text: str,
    rows: Sequence[str] = (),
    citations: Sequence[str] = (),
    type: str = "answer",
    names: Sequence[str] = (),
    **kw: Any,
) -> ToolReply:
    args = {
        "names": list(names),
        "type": type,
        "text": text,
        "rows": list(rows),
        "citations": list(citations),
    }
    return reply(tcall("finish", args), **kw)


def fin_light(text: str = TEXT_LIGHT, **kw: Any) -> ToolReply:
    return fin(text, [LIGHT_ID], [LIGHT_PID], **kw)


def fin_bad() -> ToolReply:
    return fin_light(TEXT_LIGHT_BAD)


def fin_refusal(text: str = TEXT_REFUSAL) -> ToolReply:
    return fin(text, type="refusal")


# --- errors the OpenAI SDK raises ------------------------------------------------

_REQ = httpx.Request("POST", "https://unit-test.openai.azure.com/chat")


def _resp(code: int) -> httpx.Response:
    return httpx.Response(code, request=_REQ)


def rate_limit() -> Exception:
    return openai.RateLimitError("slow down", response=_resp(429), body=None)


def timeout() -> Exception:
    return openai.APITimeoutError(request=_REQ)


def connection() -> Exception:
    return openai.APIConnectionError(request=_REQ)


def server_error() -> Exception:
    return openai.InternalServerError("oops", response=_resp(500), body=None)


def bad_request() -> Exception:
    return openai.BadRequestError("bad", response=_resp(400), body=None)


# --- clock, sleep, rig ---------------------------------------------------------


class Clock:
    def __init__(self, start: float = 1000.0) -> None:
        self.t = start

    def __call__(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += seconds


Item = ToolReply | Exception | Callable[[list[dict[str, Any]]], ToolReply]


class Rig:
    """An `Agent` over a scripted driver. Every script item is wrapped so the
    messages of each LLM call are snapshotted (`snaps[i]`, counting failed
    attempts too) whatever the item is."""

    def __init__(self, ctx: ToolContext | None = None, spy: Spy | None = None) -> None:
        self.spy = spy or Spy()
        self.ctx = ctx or make_ctx(self.spy)
        self.clock = Clock()
        self.start_time = self.clock.t
        self.sleeps: list[float] = []
        self.snaps: list[list[dict[str, Any]]] = []
        self.fallback_calls: list[tuple[str, date, date | None]] = []
        self.events: list[Any] = []
        self.writer: FakeToolChat | None = None

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.clock.advance(seconds)

    def fallback(self, question: str, current: date, as_of: date | None) -> Generated:
        self.fallback_calls.append((question, current, as_of))
        return Generated(text=FAST_PATH_TEXT, ranked=(), context=())

    def _wrap(self, item: Item) -> Callable[[list[dict[str, Any]]], ToolReply]:
        def run(messages: list[dict[str, Any]]) -> ToolReply:
            self.snaps.append(copy.deepcopy(messages))
            if isinstance(item, BaseException):
                raise item
            if callable(item):
                return item(messages)
            return item

        return run

    def start(
        self,
        script: Sequence[Item],
        writer: Sequence[ToolReply] | None = None,
        **kw: Any,
    ) -> "Rig":
        self.driver = FakeToolChat([self._wrap(i) for i in script])
        if writer is not None:
            self.writer = FakeToolChat(list(writer))
        self.agent = Agent(
            self.ctx,
            self.driver,
            self.fallback,
            writer=self.writer,
            clock=self.clock,
            sleep=self.sleep,
            **kw,
        )
        return self

    def run(
        self, as_of: date | None = None, question: str = QUESTION, **kw: Any
    ) -> AgentResult:
        self.events = []
        return self.agent.run(
            [{"role": "user", "content": question}],
            CURRENT,
            as_of,
            on_event=self.events.append,
            **kw,
        )


def run_script(script: Sequence[Item], **kw: Any) -> tuple[Rig, AgentResult]:
    rig = Rig().start(script, **kw)
    return rig, rig.run()


def advancing(rig: Rig, seconds: float, item: Item) -> Callable[[list[Any]], ToolReply]:
    """A script item that takes `seconds` on the fake clock, then yields `item`."""

    def run(messages: list[Any]) -> ToolReply:
        rig.clock.advance(seconds)
        if isinstance(item, BaseException):
            raise item
        assert isinstance(item, ToolReply)
        return item

    return run


def tool_messages(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [m for m in messages if m.get("role") == "tool"]


def call_names(messages: list[dict[str, Any]]) -> list[str]:
    return [
        c["function"]["name"]
        for m in messages
        for c in (m.get("tool_calls") or [])
        if m.get("role") == "assistant"
    ]


__all__ = ["Budget"]
