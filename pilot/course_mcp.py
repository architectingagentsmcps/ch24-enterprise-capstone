"""Read-only MCP tools. One module and one container for this server."""

from dataclasses import asdict
import json

from mcp.server.fastmcp import FastMCP

from .corpus import LocalTools
from .schemas import Scenario
from .store import default_store
from .chapter_features import MCP_TOOLS
from .resources import course_catalog


mcp = FastMCP("ccna-course", host="0.0.0.0", port=8002, stateless_http=True)


@mcp.resource("ccna://course/catalog", mime_type="application/json")
async def catalog():
    """Discover the six original draft lessons; this is not complete CCNA coverage."""
    return json.dumps(course_catalog(default_store()))


@mcp.tool()
async def search_course(topic: str, scenario: Scenario = "base") -> dict:
    """Find entry pointers in the bundled, single-user pilot corpus."""
    return {"matches": await LocalTools(default_store().snapshot()["documents"], scenario).search(topic)}


@mcp.tool()
async def read_course(document_id: str, scenario: Scenario = "base") -> dict:
    """Read one source; scenario references are synthetic, not database mutations."""
    document = await LocalTools(default_store().snapshot()["documents"], scenario).read(document_id)
    return {"document": asdict(document) if document else None}


for function in MCP_TOOLS:
    mcp.tool()(function)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
