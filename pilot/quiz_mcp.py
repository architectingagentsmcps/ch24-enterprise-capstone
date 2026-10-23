"""One isolated, read-only practice-resource MCP server; never learner identity."""

import asyncio
import hmac
import json
import os

from mcp.server.fastmcp import FastMCP
from starlette.responses import JSONResponse

from .resources import quiz_resource
from .store import default_store


mcp = FastMCP("ccna-practice", host="0.0.0.0", port=8003, stateless_http=True)


@mcp.resource("ccna://quiz/practice", mime_type="application/json")
async def practice():
    return json.dumps(quiz_resource(default_store()))


@mcp.resource("ccna://quiz/malformed", mime_type="application/json")
async def malformed():
    """Controlled broken-response fixture; never persisted as a source."""
    return '{"practice":'


@mcp.resource("ccna://quiz/slow", mime_type="application/json")
async def slow():
    """Controlled delay exceeds the client's fixture-only read deadline."""
    await asyncio.sleep(3)
    return json.dumps(quiz_resource(default_store()))


class ServiceScope:
    def __init__(self, app):
        self.app = app
        token = os.environ.get("QUIZ_MCP_TOKEN")
        if not token or len(token) < 32:
            raise RuntimeError("Configure a separate QUIZ_MCP_TOKEN of at least 32 characters")
        self.expected = ("Bearer " + token).encode()

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = scope.get("headers", [])
            credentials = [v for k, v in headers if k == b"authorization"]
            allowed = len(credentials) == 1 and hmac.compare_digest(credentials[0], self.expected)
            scopes = [v for k, v in headers if k == b"x-course-scope"]
            status = 401 if not allowed else 403 if scopes != [b"quiz:read"] else None
            if status:
                await JSONResponse({"detail": "SERVICE_CAPABILITY_DENIED"}, status_code=status)(
                    scope, receive, send)
                return
        await self.app(scope, receive, send)


app = mcp.streamable_http_app()
app.add_middleware(ServiceScope)
