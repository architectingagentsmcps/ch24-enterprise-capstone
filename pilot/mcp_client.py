from datetime import timedelta
import json
import logging
import os

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp.shared.exceptions import McpError

from .corpus import Document, PilotError
from .telemetry import context


logger = logging.getLogger(__name__)


class RemoteTools:
    def __init__(self, scenario="base"):
        self.scenario = scenario
        self.url = os.environ.get("MCP_URL", "http://course-mcp:8002/mcp")

    async def call(self, name, arguments):
        trace = context.get()
        headers = {"traceparent": f"00-{trace[0]}-{trace[1]}-01"} if trace else None
        try:
            if os.environ.get("CAPSTONE_AUTH_MODE", "issued") == "oidc":
                from .production_identity import service_headers
                if (not self.url.startswith("https://")
                        or not os.environ.get("PRODUCTION_CA_FILE")
                        or os.environ.get("SSL_CERT_FILE") != os.environ["PRODUCTION_CA_FILE"]
                        or any(os.environ.get(key) for key in
                               ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY",
                                "http_proxy", "https_proxy", "all_proxy"))):
                    raise ValueError("OIDC MCP requires HTTPS, the explicit CA and no proxy environment")
                headers = {**(headers or {}), **await service_headers()}
            async with streamablehttp_client(
                    self.url, headers=headers, timeout=timedelta(seconds=5),
                    sse_read_timeout=timedelta(seconds=5)) as (read, write, _):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    reply = await session.call_tool(name, {**arguments, "scenario": self.scenario})
            # SDK task groups otherwise wrap reply-validation errors as transport failures.
            if reply.isError:
                raise PilotError("TOOL_FAILED")
            text = [part.text for part in reply.content if part.type == "text"]
            if len(text) != 1:
                raise PilotError("TOOL_OUTPUT_INVALID")
            return json.loads(text[0])
        except (httpx.HTTPError, OSError, TimeoutError, McpError, ExceptionGroup) as exc:
            logger.error("MCP request failed (%s)", type(exc).__name__)
            raise PilotError("TOOL_UNAVAILABLE") from exc
        except (ValueError, UnicodeError) as exc:
            logger.error("MCP configuration or output invalid (%s)", type(exc).__name__)
            raise PilotError("TOOL_OUTPUT_INVALID") from exc

    async def search(self, topic):
        envelope = await self.call("search_course", {"topic": topic})
        if not isinstance(envelope, dict) or set(envelope) != {"matches"}:
            raise PilotError("TOOL_OUTPUT_INVALID")
        result = envelope["matches"]
        if (not isinstance(result, list) or len(result) > 128
                or any(not isinstance(item, str) or len(item) > 160 for item in result)):
            raise PilotError("TOOL_OUTPUT_INVALID")
        return result

    async def read(self, document_id):
        envelope = await self.call("read_course", {"document_id": document_id})
        if not isinstance(envelope, dict) or set(envelope) != {"document"}:
            raise PilotError("TOOL_OUTPUT_INVALID")
        result = envelope["document"]
        if result is None:
            return None
        try:
            document = Document(**result)
        except TypeError as exc:
            raise PilotError("TOOL_OUTPUT_INVALID") from exc
        if document.id != document_id:
            raise PilotError("TOOL_OUTPUT_INVALID")
        return document
