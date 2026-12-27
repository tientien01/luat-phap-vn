"""`/mcp` on the API app: Streamable HTTP with the §17.5 protections.

The SDK's transport security answers a foreign `Host` with 421 and a foreign
`Origin` with 403 (a missing `Origin` passes); a per-IP limit runs before it.
Requests need no session: JSON responses, a throwaway session per legacy
request, and protocol 2026-07-28 requests are sessionless anyway.
"""

from collections.abc import Callable

from mcp.server import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from mcp.server.transport_security import TransportSecuritySettings
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.types import ASGIApp, Receive, Scope, Send

LOCALHOST = ("127.0.0.1:*", "localhost:*", "[::1]:*")
PATH = "/mcp"


class _Limited:
    """Counts every `/mcp` request against its own per-IP limit (429)."""

    def __init__(
        self, app: ASGIApp, acquire: Callable[[str], int | None],
        client_ip: Callable[[Request], str],
    ) -> None:  # fmt: skip
        self.app, self.acquire, self.client_ip = app, acquire, client_ip

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            wait = self.acquire(self.client_ip(Request(scope)))
            if wait is not None:
                response = JSONResponse(
                    {"detail": "too many requests"}, status_code=429,
                    headers={"Retry-After": str(wait)},
                )  # fmt: skip
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


def mcp_route(
    server: Server[object],
    allowed_hosts: tuple[str, ...],
    allowed_origins: tuple[str, ...],
    acquire: Callable[[str], int | None],
    client_ip: Callable[[Request], str],
) -> tuple[Route, StreamableHTTPSessionManager]:
    """The `/mcp` route and the session manager the host app's lifespan must
    run (a mounted app's own lifespan never runs)."""
    security = TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=list(allowed_hosts or LOCALHOST),
        allowed_origins=list(allowed_origins),
    )
    sub = server.streamable_http_app(
        streamable_http_path=PATH,
        json_response=True,
        stateless_http=True,
        transport_security=security,
    )
    route = Route(PATH, endpoint=_Limited(sub, acquire, client_ip))
    return route, server.session_manager
