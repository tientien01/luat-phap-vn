"""The MCP server: `PUBLIC_TOOLS` behind a low-level `mcp.server.Server`.

Schemas come from the tools' own Pydantic models and every call goes through
`agent.tools.call`, so bounds, rejected extra fields and hints are the same
for the agent and for MCP clients. Holds no state between requests.
"""

import json
import threading
from collections.abc import Callable
from typing import Any

from mcp.server import Server, ServerRequestContext
from mcp.types import (
    CallToolRequestParams,
    CallToolResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
    Tool,
)

from luatgt.agent.envelope import Envelope, error
from luatgt.agent.tools import PUBLIC_TOOLS, ToolContext, call

INSTRUCTIONS = (
    "Vietnamese road-traffic law lookup, every result dated. Resolve the date "
    "first (resolve_date), then look up violations or provisions valid at that "
    "date. Cite only provisions and amounts that tool results returned; never "
    "state a fine, point or period from memory. Before answering, call "
    "verify_answer with your answer, the result_ids and provision_ids it relied "
    "on and as_of, and fix every problem it reports. A not_found result means "
    "the corpus has no match: say so instead of guessing."
)
HEAVY = frozenset({"search_provisions", "lookup_violation"})  # run the reranker
BUSY = "busy: the server is answering other questions; retry in 5 seconds"

_OUTPUT = Envelope.model_json_schema()
_TOOLS = [
    Tool(
        name=name,
        description=" ".join((fn.__doc__ or name).split()),
        input_schema=model.model_json_schema(),
        output_schema=_OUTPUT,
    )
    for name, (model, fn) in PUBLIC_TOOLS.items()
]


def _result(envelope: Envelope) -> CallToolResult:
    data: dict[str, Any] = envelope.model_dump(mode="json")
    return CallToolResult(
        content=[TextContent(type="text", text=json.dumps(data, ensure_ascii=False))],
        structured_content=data,
        is_error=envelope.status == "error",
    )


def build_server(
    context: ToolContext | Callable[[], ToolContext],
    slots: threading.Semaphore | None = None,
) -> Server[Any]:
    """`context` may be a callable, read per call (the served context exists
    only after the app's startup); `slots` is shared with `/api/ask`."""

    def ctx() -> ToolContext:
        return context if isinstance(context, ToolContext) else context()

    async def list_tools(
        _: ServerRequestContext[Any], __: PaginatedRequestParams | None
    ) -> ListToolsResult:
        return ListToolsResult(tools=_TOOLS)

    async def call_tool(
        _: ServerRequestContext[Any], params: CallToolRequestParams
    ) -> CallToolResult:
        name, args = params.name, params.arguments or {}
        if name not in HEAVY or slots is None:
            return _result(call(ctx(), name, args, PUBLIC_TOOLS))
        if not slots.acquire(blocking=False):
            return _result(error(BUSY))
        try:
            return _result(call(ctx(), name, args, PUBLIC_TOOLS))
        finally:
            slots.release()

    return Server(
        "luatgt",
        version="0.1.0",
        instructions=INSTRUCTIONS,
        on_list_tools=list_tools,
        on_call_tool=call_tool,
    )
