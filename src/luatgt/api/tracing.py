"""Langfuse Cloud tracing (SPEC §8.1): one trace per `/api/ask`, keyed by
the API's trace_id. A no-op without keys, so local runs and tests send
nothing out."""

import importlib
import logging
import os
from collections.abc import Mapping
from typing import Any, Protocol

log = logging.getLogger("luatgt.api")


class Tracer(Protocol):
    def record(self, *, trace_id: str, question: str, **fields: Any) -> None: ...

    def score(self, *, trace_id: str, rating: int, comment: str | None) -> None: ...


class NoopTracer:
    def record(self, *, trace_id: str, question: str, **fields: Any) -> None:
        pass

    def score(self, *, trace_id: str, rating: int, comment: str | None) -> None:
        pass


class LangfuseTracer:
    def __init__(self, env: Mapping[str, str]) -> None:
        langfuse = importlib.import_module("langfuse")  # only when keys exist
        self.client = langfuse.Langfuse(
            public_key=env["LANGFUSE_PUBLIC_KEY"],
            secret_key=env["LANGFUSE_SECRET_KEY"],
            # region URL (e.g. https://jp.cloud.langfuse.com); keys work only
            # in their region. LANGFUSE_HOST is the SDK's older name.
            base_url=env.get("LANGFUSE_BASE_URL") or env.get("LANGFUSE_HOST") or None,
        )

    def record(self, *, trace_id: str, question: str, **fields: Any) -> None:
        response = fields.pop("response", None)
        self.client.start_observation(
            trace_context={"trace_id": trace_id},
            name="ask",
            input={"question": question, "as_of": str(fields.pop("as_of", None))},
            output=response,
            metadata=fields,
        ).end()  # exported in the background by the SDK

    def score(self, *, trace_id: str, rating: int, comment: str | None) -> None:
        self.client.create_score(
            trace_id=trace_id, name="user_feedback", value=rating, comment=comment
        )


def make_tracer(env: Mapping[str, str] = os.environ) -> Tracer:
    if env.get("LANGFUSE_PUBLIC_KEY") and env.get("LANGFUSE_SECRET_KEY"):
        return LangfuseTracer(env)
    return NoopTracer()
