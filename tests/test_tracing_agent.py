"""Tracing of an agent run (M9a step 4e).

Source: docs/plans/completed/m9a-agent-mcp.md "Step 4 detail" (Design: Tracing,
Interface: `Tracer.record_agent`) and docs/product/agent.md 17.4 ("each loop
step is a tracing span"). A fake `langfuse` module records the observations.
"""

import sys
import types
from typing import Any, ClassVar

import pytest
from agent_support import Rig, fin_light, look

from luatgt.agent.loop import AgentResult
from luatgt.api import tracing

ENV = {"LANGFUSE_PUBLIC_KEY": "pk", "LANGFUSE_SECRET_KEY": "sk"}


class FakeObservation:
    def __init__(self, log: list[tuple[str, str]], name: str, kw: dict[str, Any]):
        self.log = log
        self.name = name
        self.kw = kw
        self.children: list[FakeObservation] = []

    def start_observation(self, **kw: Any) -> "FakeObservation":
        child = FakeObservation(self.log, kw["name"], kw)
        self.children.append(child)
        return child

    def end(self, **kw: Any) -> None:
        self.log.append(("end", self.name))


class FakeLangfuse:
    instances: ClassVar[list["FakeLangfuse"]] = []

    def __init__(self, **kw: Any) -> None:
        self.roots: list[FakeObservation] = []
        self.log: list[tuple[str, str]] = []
        self.start_kwargs: list[dict[str, Any]] = []
        FakeLangfuse.instances.append(self)

    def start_observation(self, **kw: Any) -> FakeObservation:
        self.start_kwargs.append(kw)
        root = FakeObservation(self.log, kw["name"], kw)
        self.roots.append(root)
        return root


@pytest.fixture
def tracer(monkeypatch: pytest.MonkeyPatch) -> tracing.Tracer:
    FakeLangfuse.instances = []
    module = types.SimpleNamespace(Langfuse=FakeLangfuse)
    monkeypatch.setitem(sys.modules, "langfuse", module)
    return tracing.make_tracer(ENV)


def an_agent_result() -> AgentResult:
    rig = Rig().start([look(), fin_light()])
    return rig.run()


AS_TYPE = {"llm": "generation", "tool": "tool"}


def test_record_agent_writes_a_root_and_one_child_per_step(
    tracer: tracing.Tracer,
) -> None:
    result = an_agent_result()
    tracer.record_agent(trace_id="trace-1", question="Q?", result=result)
    (client,) = FakeLangfuse.instances
    (root_kw,) = client.start_kwargs
    assert root_kw["trace_context"] == {"trace_id": "trace-1"}
    assert root_kw["name"] == "agent"
    (root,) = client.roots
    assert len(root.children) == len(result.steps)
    for child, step in zip(root.children, result.steps, strict=True):
        assert child.name == step.name
        assert child.kw["as_type"] == AS_TYPE.get(step.kind, "span")


def test_every_observation_is_ended_and_the_root_last(tracer: tracing.Tracer) -> None:
    result = an_agent_result()
    tracer.record_agent(trace_id="trace-2", question="Q?", result=result)
    (client,) = FakeLangfuse.instances
    ended = [name for _, name in client.log]
    assert len(ended) == len(result.steps) + 1
    assert ended[-1] == "agent"
    assert sorted(ended[:-1]) == sorted(s.name for s in result.steps)


def test_a_fallback_run_traces_its_steps_too(tracer: tracing.Tracer) -> None:
    from agent_support import bad_request

    result = Rig().start([bad_request()]).run()
    tracer.record_agent(trace_id="trace-3", question="Q?", result=result)
    (client,) = FakeLangfuse.instances
    (root,) = client.roots
    assert len(root.children) == len(result.steps)
    assert client.log[-1] == ("end", "agent")


def test_noop_tracer_record_agent_does_nothing() -> None:
    result = an_agent_result()
    assert (
        tracing.NoopTracer().record_agent(trace_id="t", question="Q?", result=result)
        is None
    )
    assert isinstance(tracing.make_tracer({}), tracing.NoopTracer)
