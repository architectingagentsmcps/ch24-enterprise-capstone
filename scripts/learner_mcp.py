"""Initialize native MCP, list tools, and check one valid and one invalid IPv4 call."""

import argparse
import asyncio
from datetime import timedelta
import json
import os
from pathlib import Path
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from learner_support import private_directory


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pilot.production_identity import service_headers


def payload(reply):
    if reply.isError:
        raise ValueError("MCP returned a tool execution error, not an expected typed denial")
    parts = [part.text for part in reply.content if part.type == "text"]
    if len(parts) != 1:
        raise ValueError("Expected one JSON text result from the tool")
    value = json.loads(parts[0])
    if not isinstance(value, dict):
        raise ValueError("MCP result is not a JSON object")
    return value


async def example(private):
    private = private_directory(private)
    if any(os.environ.get(key) for key in (
            "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy")):
        raise ValueError("Run this local MCP example without proxy environment variables; "
                         "see the runbook's env -u command")
    os.environ.update({
        "SSL_CERT_FILE": str(private / "ca.crt"),
        "PRODUCTION_CA_FILE": str(private / "ca.crt"),
        "OIDC_TOKEN_URL": "https://localhost:19444/realms/coach/protocol/openid-connect/token",
        "OIDC_SERVICE_SECRET_FILE": str(private / "worker"),
    })
    headers = await service_headers()
    async with streamablehttp_client(
            "https://localhost:19445/mcp", headers=headers,
            timeout=timedelta(seconds=10),
            sse_read_timeout=timedelta(seconds=10)) as (read, write, _):
        async with ClientSession(read, write) as session:
            initialized = await session.initialize()
            tools = await session.list_tools()
            names = sorted(tool.name for tool in tools.tools)
            if "calculate_ipv4" not in names:
                raise ValueError("The server did not advertise calculate_ipv4")
            valid = payload(await session.call_tool(
                "calculate_ipv4", {"cidr": "192.0.2.70/26", "scenario": "base"}))
            if (valid.get("status") != "completed"
                    or not isinstance(valid.get("result"), dict)
                    or valid["result"].get("network") != "192.0.2.64/26"
                    or valid["result"].get("broadcast") != "192.0.2.127"
                    or valid["result"].get("usable_hosts") != 62):
                raise ValueError("Valid IPv4 call did not satisfy the declared result contract")
            invalid = payload(await session.call_tool(
                "calculate_ipv4", {"cidr": "999.0.0.1/24", "scenario": "base"}))
            if invalid != {"status": "denied", "reason_code": "INVALID_IPV4_CIDR"}:
                raise ValueError("Invalid IPv4 input was not rejected with the expected typed denial")
    return {"protocol": initialized.protocolVersion, "tools": names,
            "valid_call": valid, "invalid_call": invalid, "checks": "passed"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("private_directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(asyncio.run(example(args.private_directory)), indent=2))
