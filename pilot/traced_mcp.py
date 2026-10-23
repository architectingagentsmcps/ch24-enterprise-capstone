"""Actual native MCP transport with propagated correlation, in its own server container."""

import uvicorn

from .course_mcp import mcp
from .store import default_store
from .telemetry import context, parse_parent, span


class TraceMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        headers = dict(scope.get("headers", []))
        parent = parse_parent(headers.get(b"traceparent", b"").decode("ascii", errors="replace"))
        if scope["type"] == "http" and scope["method"] == "POST" and parent:
            with span(default_store(), parent[0], "course-mcp", "mcp.http", parent[1]):
                await self.app(scope, receive, send)
        else:
            await self.app(scope, receive, send)


app = mcp.streamable_http_app()
app.add_middleware(TraceMiddleware)

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
