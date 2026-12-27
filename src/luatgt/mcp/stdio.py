"""Serve the MCP tools over stdin/stdout (local clients such as Claude Desktop)."""

import anyio
from mcp.server.models import InitializationOptions
from mcp.server.stdio import stdio_server

from luatgt.agent.tools import ToolContext
from luatgt.mcp.server import build_server


def serve(ctx: ToolContext) -> None:
    """Block until stdin closes."""
    server = build_server(ctx)

    async def run() -> None:
        async with stdio_server() as (read, write):
            options: InitializationOptions = server.create_initialization_options()
            await server.run(read, write, options)

    anyio.run(run)
