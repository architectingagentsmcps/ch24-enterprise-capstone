"""Native resource discovery/read, with bounded transport and post-context validation."""

from datetime import timedelta
import json
import logging
import os

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.shared.exceptions import McpError

from .corpus import PilotError


logger = logging.getLogger(__name__)
URIS = {"course": "ccna://course/catalog", "quiz": "ccna://quiz/practice"}


def transport_code(exc):
    if isinstance(exc, BaseExceptionGroup):
        codes = [transport_code(child) for child in exc.exceptions]
        for code in ("MCP_SCOPE_DENIED", "MCP_AUTH_FAILED", "MCP_TIMEOUT"):
            if code in codes:
                return code
    if isinstance(exc, httpx.HTTPStatusError):
        if exc.response.status_code == 403:
            return "MCP_SCOPE_DENIED"
        if exc.response.status_code == 401:
            return "MCP_AUTH_FAILED"
    if isinstance(exc, (TimeoutError, httpx.TimeoutException)):
        return "MCP_TIMEOUT"
    return "MCP_UNAVAILABLE"


class ResourceClient:
    async def fetch(self, server, fixture="base"):
        uri = URIS[server]
        headers = {}
        timeout = 3
        if server == "quiz":
            token = os.environ.get("QUIZ_MCP_TOKEN")
            if not token:
                raise PilotError("MCP_AUTH_NOT_CONFIGURED")
            headers = {"Authorization": "Bearer " + token,
                       "X-Course-Scope": "denied" if fixture == "forbidden" else "quiz:read"}
            if fixture in ("malformed", "timeout"):
                uri = "ccna://quiz/" + ("malformed" if fixture == "malformed" else "slow")
            if fixture == "timeout":
                timeout = 0.3
        url = os.environ.get("QUIZ_MCP_URL", "http://quiz-mcp:8003/mcp") if server == "quiz" else (
            os.environ.get("MCP_URL", "http://course-mcp:8002/mcp"))
        try:
            async with streamablehttp_client(
                    url, headers=headers, timeout=timedelta(seconds=timeout),
                    sse_read_timeout=timedelta(seconds=timeout)) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    resources = await session.list_resources()
                    discovered = [str(resource.uri) for resource in resources.resources]
                    reply = await session.read_resource(uri) if uri in discovered else None
        except (httpx.HTTPError, OSError, TimeoutError, McpError, ExceptionGroup) as exc:
            code = transport_code(exc)
            logger.error("Resource transport failed (%s)", code)
            raise PilotError(code) from exc
        if (not 1 <= len(discovered) <= 8 or len(set(discovered)) != len(discovered)
                or any(len(value) > 160 for value in discovered)
                or reply is None or len(reply.contents) != 1):
            raise PilotError("MCP_PAYLOAD_INVALID")
        content = reply.contents[0]
        if (str(content.uri) != uri or not hasattr(content, "text")
                or content.mimeType != "application/json"):
            raise PilotError("MCP_PAYLOAD_INVALID")
        if len(content.text.encode()) > 24000:
            raise PilotError("MCP_PAYLOAD_INVALID")
        try:
            payload = json.loads(content.text)
        except (ValueError, UnicodeError) as exc:
            raise PilotError("MCP_PAYLOAD_INVALID") from exc
        return payload, discovered, uri
