"""Langfuse Cloud tracing (SPEC §8.1): one trace per `/api/ask`, keyed by
the API's trace_id. A no-op without keys, so local runs and tests send
nothing out."""

import contextlib
import importlib
import logging
import os
from collections.abc import Mapping
from typing import Any, Protocol

log = logging.getLogger("luatgt.api")


class Tracer(Protocol):
    def record(self, *, trace_id: str, question: str, **fields: Any) -> None: ...

    def score(self, *, trace_id: str, rating: int, comment: str | None) -> None: ...

    def record_agent(self, *, trace_id: str, question: str, result: Any) -> None: ...


_AS_TYPE = {"llm": "generation", "tool": "tool"}  # other step kinds: span


class NoopTracer:
    def record(self, *, trace_id: str, question: str, **fields: Any) -> None:
        pass

    def score(self, *, trace_id: str, rating: int, comment: str | None) -> None:
        pass

    def record_agent(self, *, trace_id: str, question: str, result: Any) -> None:
        pass


class LangfuseTracer:
    def __init__(self, env: Mapping[str, str]) -> None:
        langfuse = importlib.import_module("langfuse")  # only when keys exist
        self.langfuse = langfuse  # propagate_attributes: trace-level tags
        self.client = langfuse.Langfuse(
            public_key=env["LANGFUSE_PUBLIC_KEY"],
            secret_key=env["LANGFUSE_SECRET_KEY"],
            # region URL (e.g. https://jp.cloud.langfuse.com); keys work only
            # in their region. LANGFUSE_HOST is the SDK's older name.
            base_url=env.get("LANGFUSE_BASE_URL") or env.get("LANGFUSE_HOST") or None,
        )

    def record(self, *, trace_id: str, question: str, **fields: Any) -> None:
        """`fields` beyond `response` and `as_of` become metadata; `tags`
        (filters in the Langfuse UI) go on the trace."""
        response = fields.pop("response", None)
        as_of = fields.pop("as_of", None)
        tags = fields.pop("tags", None)
        tagged = self.langfuse.propagate_attributes(tags=tags) if tags else None
        with tagged or contextlib.nullcontext():
            self.client.start_observation(
                trace_context={"trace_id": trace_id},
                name="ask",
                input={"question": question, "as_of": str(as_of)},
                output=response,
                metadata=fields,
            ).end()  # exported in the background by the SDK

    def record_agent(self, *, trace_id: str, question: str, result: Any) -> None:
        """One root `agent` observation with one child per loop step (SPEC
        §17.4): model calls as generations with token usage, tools as tools."""
        root = self.client.start_observation(
            trace_context={"trace_id": trace_id},
            name="agent",
            input={"question": question},
            output={"status": result.status, "text": result.text},
            metadata={
                "fallback_reason": result.fallback_reason,
                "tool_steps": result.tool_steps,
                "usage": result.usage,
                "prompt_version": result.prompt_version,
            },
        )
        for step in result.steps:
            extra: dict[str, Any] = {}
            if step.kind == "llm":
                extra["model"] = step.name
                extra["usage_details"] = {
                    "input": step.prompt_tokens,
                    "output": step.completion_tokens,
                }
            child = root.start_observation(
                name=step.name,
                as_type=_AS_TYPE.get(step.kind, "span"),
                input=step.args,
                metadata={
                    "kind": step.kind,
                    "status": step.status,
                    "started": step.started,
                    "ended": step.ended,
                    "forced": step.forced,
                },
                **extra,
            )
            child.end()
        root.end()  # children first: the SDK exports each on end()

    def score(self, *, trace_id: str, rating: int, comment: str | None) -> None:
        self.client.create_score(
            trace_id=trace_id, name="user_feedback", value=rating, comment=comment
        )


def make_tracer(env: Mapping[str, str] = os.environ) -> Tracer:
    if env.get("LANGFUSE_PUBLIC_KEY") and env.get("LANGFUSE_SECRET_KEY"):
        return LangfuseTracer(env)
    return NoopTracer()
