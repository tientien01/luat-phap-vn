"""Builder tests for `eval/run_agent_eval.py` (plan m9a step 6b): routing,
infra errors, evidence, cost, per-row info, repeats and the CLI guards.
Fakes only: no LLM, no models, no corpus."""

import json
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from eval import run_agent_eval as rae
from eval.gold_total import GoldRow, compute_total, gold_answer
from eval.schema import Sample
from luatgt.agent.loop import AgentResult, Step
from luatgt.generation.generate import Generated
from luatgt.retrieval import query_understanding as qu

AFTER = date(2026, 12, 23)
ROWS = (
    GoldRow("d#1", 4_000_000, 6_000_000, 2, None, None),
    GoldRow("d#2", 2_000_000, 4_000_000, 2, None, None),
)
GOLD = compute_total(ROWS, AFTER)
RIGHT = "Tổng mức phạt tiền là từ 6.000.000 đồng đến 10.000.000 đồng, bị trừ 2 điểm."


def sample(category: str = "F", sid: str = "F001") -> Sample:
    is_f = category == "F"
    return Sample(
        id=sid,
        question="Vượt xe nơi cấm vượt và chở đất không che đậy bị phạt bao nhiêu?",
        as_of=AFTER,
        gold_provision_ids=("d#1", "d#2"),
        gold_answer=gold_answer(ROWS, GOLD) if is_f else "Phạt 4.000.000 đồng.",
        category=category,
        vehicle_type="car",
        split="dev",
        style="legal",
        gold_rows=ROWS if is_f else None,
        gold_total=GOLD if is_f else None,
    )


def row(pid: str, lo: int, hi: int, pts: int) -> dict[str, Any]:
    return {"provision_id": pid, "fine_min": lo, "fine_max": hi, "points": pts}


def result(
    *,
    status: str = "answer",
    text: str = RIGHT,
    rows: list[dict[str, Any]] | None = None,
    total: dict[str, Any] | None = None,
    reason: str | None = None,
    fallback: Generated | None = None,
    tool_text: str = '{"result_id": "viol:d#1@2025-01-01:car"} viol:d#2@2025-01-01:car',
) -> AgentResult:
    steps = [
        Step(0, "llm", "mini", None, "ok", 0.0, 1.0, 1000, 100),
        Step(1, "tool", "lookup_violation", {}, "ok", 1.0, 1.5),
        Step(2, "llm", "big", None, "ok", 1.5, 3.0, 2000, 200, forced=True),
        Step(3, "check", "finish", {}, "ok", 3.0, 3.1),
    ]
    return AgentResult(
        status=status,
        text=text,
        rows=rows
        if rows is not None
        else [
            row("d#1", 4_000_000, 6_000_000, 2),
            row("d#2", 2_000_000, 4_000_000, 2),
        ],
        total=total
        if total is not None
        else {
            "fine_min": 6_000_000,
            "fine_max": 10_000_000,
            "points": 2,
            "suspensions": [],
        },
        citations=["d#1", "d#2"],
        steps=steps,
        tool_steps=1,
        usage={"prompt_tokens": 3000, "completion_tokens": 300, "cached_tokens": 1500},
        timings={"total": 3.1},
        fallback_reason=reason,
        fallback=fallback,
        messages=[
            {"role": "user", "content": "q"},
            {"role": "tool", "content": tool_text},
        ],
    )


class FakePipeline:
    def __init__(self) -> None:
        self.understand_chat = type("C", (), {"usage": None})()
        self.calls: list[tuple[str, Any]] = []

    def answer(self, question: str, current: date, as_of: date | None = None,
               query: Any = None, **_: Any) -> Generated:  # fmt: skip
        self.calls.append((question, query))
        return Generated(
            text="Phạt từ 4.000.000 đồng đến 6.000.000 đồng.", ranked=(), context=()
        )


class FakeAgent:
    def __init__(self, out: AgentResult | Exception) -> None:
        self.out = out
        self.calls = 0

    def run(
        self, messages: Any, current: date, as_of: Any = None, **kw: Any
    ) -> AgentResult:
        self.calls += 1
        if isinstance(self.out, Exception):
            raise self.out
        return self.out


ROLES = {"mini": "draft", "big": "answer"}


def system(
    monkeypatch: pytest.MonkeyPatch, intent: str, agent: FakeAgent
) -> rae.AgentSystem:
    monkeypatch.setattr(qu, "understand", lambda chat, q: qu.Query(intent, "car", q))
    return rae.AgentSystem("AHYB", FakePipeline(), agent, ROLES)  # type: ignore[arg-type]


def test_fast_intent_never_calls_the_agent(monkeypatch: pytest.MonkeyPatch) -> None:
    agent = FakeAgent(result())
    sys_ = system(monkeypatch, "fine_lookup", agent)
    a = sys_.answer(sample("A", "A001"), AFTER)
    assert agent.calls == 0
    assert a.info["route"] == "fast" and a.info["intent"] == "fine_lookup"
    assert (
        sys_.pipeline.calls[0][1].intent == "fine_lookup"
    )  # the same query, no re-understand


def test_routed_intent_runs_the_agent_and_records_its_facts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a = system(monkeypatch, "multi_violation", FakeAgent(result())).answer(
        sample(), AFTER
    )
    info = a.info
    assert a.text == RIGHT and info["route"] == "agent" and info["status"] == "answer"
    assert info["evidence_recall"] == 1.0
    assert info["structured_total_correct"] is True and info["failure_class"] is None
    assert info["stages"] == {"llm": 2.5, "tool": 0.5, "check": 0.1, "fallback": 0.0}
    assert info["forced"] == 1 and info["picked"] == ["d#1", "d#2"]
    # mini 1000 prompt (half cached) + 100 out; big 2000 (half cached) + 200 out
    mini = 500 * 0.40e-6 + 500 * 0.10e-6 + 100 * 1.60e-6
    big = 1000 * 2.00e-6 + 1000 * 0.50e-6 + 200 * 8.00e-6
    assert info["usd"] == pytest.approx(mini + big, abs=1e-6)


def test_wrong_pick_is_classified(monkeypatch: pytest.MonkeyPatch) -> None:
    out = result(rows=[row("d#1", 4_000_000, 6_000_000, 2)],
                 total={"fine_min": 4_000_000, "fine_max": 6_000_000, "points": 2})  # fmt: skip
    info = (
        system(monkeypatch, "multi_violation", FakeAgent(out))
        .answer(sample(), AFTER)
        .info
    )
    assert info["structured_total_correct"] is False
    assert info["failure_class"] == "not_picked"


def test_gold_never_shown_is_classified(monkeypatch: pytest.MonkeyPatch) -> None:
    out = result(tool_text="viol:d#1@2025-01-01:car", rows=[row("d#1", 4_000_000, 6_000_000, 2)],
                 total={"fine_min": 4_000_000, "fine_max": 6_000_000, "points": 2})  # fmt: skip
    info = (
        system(monkeypatch, "multi_violation", FakeAgent(out))
        .answer(sample(), AFTER)
        .info
    )
    assert info["evidence_recall"] == 0.5
    assert info["failure_class"] == "gold_not_in_candidates"


def test_llm_error_fallback_is_an_infra_error(monkeypatch: pytest.MonkeyPatch) -> None:
    gen = Generated(text="fast text", ranked=(), context=())
    out = result(status="fallback", text="fast text", rows=[], total={}, reason="llm_error",
                 fallback=gen)  # fmt: skip
    info = (
        system(monkeypatch, "multi_violation", FakeAgent(out))
        .answer(sample(), AFTER)
        .info
    )
    assert info["infra_error"] == "llm_error" and info["failure_class"] == "fallback"


def test_agent_exception_is_an_infra_error_with_empty_answer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    a = system(monkeypatch, "multi_violation", FakeAgent(RuntimeError("boom"))).answer(
        sample(), AFTER
    )
    assert a.text == "" and a.info["infra_error"] == "RuntimeError: boom"


def test_seen_provisions_reads_result_ids_and_search_hits() -> None:
    msgs = [
        {"role": "assistant", "content": "viol:ignored@2025-01-01:car"},
        {"role": "tool", "content": json.dumps({"r": "viol:a#1@2025-01-01:car"})},
        {
            "role": "tool",
            "content": '{"provision_ids": ["b#2", "a#1"], "provision_id": "c#3"}',
        },
    ]
    assert rae.seen_provisions(msgs) == ["a#1", "b#2", "c#3"]


def test_run_keeps_retrieval_metrics_na_on_agent_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sys_ = system(monkeypatch, "multi_violation", FakeAgent(result()))
    (r,) = rae.run([sample()], sys_, {}, AFTER, max_cost=5.0)
    assert r.scores["recall@5"] is None and r.scores["mrr"] is None
    assert r.scores["total_fine_accuracy"] == 1.0
    assert "latency_s" in r.info


class Billed:
    """A model whose inner usage counter moves only on billed calls."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.usage = {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0}


class BillingAgent(FakeAgent):
    def __init__(self, out: AgentResult, billed: bool) -> None:
        super().__init__(out)
        self.driver = Billed("mini")
        self.writer = None
        self.billed = billed

    def run(
        self, messages: Any, current: date, as_of: Any = None, **kw: Any
    ) -> AgentResult:
        if self.billed:  # 1M prompt tokens of mini: 0.40 USD
            self.driver.usage["prompt_tokens"] += 1_000_000
        return super().run(messages, current, as_of, **kw)


def test_run_stops_when_billed_spend_passes_the_cap(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sys_ = system(monkeypatch, "multi_violation", BillingAgent(result(), billed=True))
    with pytest.raises(SystemExit, match="max-cost"):
        rae.run([sample(sid="F001"), sample(sid="F002")], sys_, {}, AFTER, max_cost=0.3)


def test_cache_hits_never_trip_the_cap(monkeypatch: pytest.MonkeyPatch) -> None:
    # every row still reports its step-based cost, but nothing was billed
    sys_ = system(monkeypatch, "multi_violation", BillingAgent(result(), billed=False))
    out = rae.run(
        [sample(sid=f"F00{i}") for i in range(1, 4)], sys_, {}, AFTER, max_cost=0.0
    )
    assert len(out) == 3 and all(r.info["usd"] > 0 for r in out)


def test_trials_and_summary(monkeypatch: pytest.MonkeyPatch) -> None:
    good = rae.run([sample()], system(monkeypatch, "multi_violation", FakeAgent(result())),
                   {}, AFTER, 5.0)  # fmt: skip
    bad = rae.run([sample()], system(monkeypatch, "multi_violation",
                                     FakeAgent(RuntimeError("429"))), {}, AFTER, 5.0)  # fmt: skip
    assert rae.trials([good, bad]) == {"F001": [True, None]}
    fast = rae.run([sample("A", "A001")], system(monkeypatch, "multi_violation",
                                                 FakeAgent(result())), {}, AFTER, 5.0)  # fmt: skip
    s = rae.system_summary(good + fast)
    assert s["router_accuracy"] == 0.5  # A routed to the agent is a miss
    assert s["agent_questions"] == 2 and s["fallback_rate"] == 0.0
    assert s["latency"]["fast"] is None and s["latency"]["agent"]["n"] == 2


@pytest.mark.parametrize(
    "extra",
    [
        ["--repeat", "3"],
        ["--ids", "F001"],
        ["--groups", "F"],
        ["--no-force-finish"],
        ["--no-prefill-date"],
        ["--steps", "15"],
    ],
)
def test_test_split_refuses_dev_only_options(extra: list[str]) -> None:
    assert rae.main(["--config", "AMINI", "--split", "test", *extra]) == 1


def test_configs_match_the_plan() -> None:
    assert rae.CONFIGS == {
        "A41": ("answer", None),
        "AMINI": ("draft", None),
        "AHYB": ("draft", "answer"),
    }


def test_fast_path_refuses_like_the_served_pipeline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """The E12 inside the system had no refusal threshold while `/api/ask`
    and every E12 run use 0.5, so the two sides of a comparison differed."""
    from eval.baselines import e
    from luatgt.api import main as api
    from luatgt.ingest import extract, index
    from luatgt.retrieval import embed, expand, rerank

    seen: dict[str, Any] = {}

    class Encoder:
        def __init__(self, *_: Any) -> None: ...
        def count_tokens(self, _: str) -> int:
            return 1

    def build(name: str, *_: Any, **kwargs: Any) -> str:
        seen.update(kwargs, name=name)
        return "e12"

    monkeypatch.setattr(e, "E", build)
    monkeypatch.setattr(embed, "OnnxEmbedder", Encoder)
    monkeypatch.setattr(rerank, "OnnxReranker", Encoder)
    monkeypatch.setattr(rerank, "CachedReranker", lambda *_: None)
    monkeypatch.setattr(
        extract, "load_violations", lambda _: [SimpleNamespace(vehicle_type="car")]
    )
    monkeypatch.setattr(index, "load_chunks", lambda *_: [])
    monkeypatch.setattr(expand, "load_graph", lambda _: {})
    monkeypatch.setattr(rae, "load_corpus", lambda _: {})

    assert rae.build_e12(None, tmp_path, tmp_path / "v.jsonl", "int8") == "e12"
    assert seen["name"] == "E12"
    assert seen["refuse_below"] == api.REFUSE_BELOW == 0.5
