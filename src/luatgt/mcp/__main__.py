"""`uv run python -m luatgt.mcp`: the stdio server over the local corpus and
ONNX models (or Postgres when `DATABASE_URL` is set). No LLM is called."""

from collections.abc import Callable
from typing import Any

from luatgt.agent.backends import offline_history, pipeline_context
from luatgt.api.main import build_pipeline
from luatgt.db.store import PgDense, PgStore
from luatgt.mcp.stdio import serve


class _NoChat:
    """The tools never write with an LLM; a call here is a bug."""

    def complete(self, *_: Any, **__: Any) -> str:
        raise RuntimeError("the MCP tools do not call an LLM")

    def __getattr__(self, name: str) -> Callable[..., Any]:
        return self.complete


def main() -> None:
    pipeline = build_pipeline(chat=_NoChat())  # type: ignore[arg-type]
    db = pipeline.dense.db if isinstance(pipeline.dense, PgDense) else None
    history = PgStore(db).history if db is not None else offline_history()
    serve(pipeline_context(pipeline, history))


if __name__ == "__main__":
    main()
