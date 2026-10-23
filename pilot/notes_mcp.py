from mcp.server.fastmcp import FastMCP

from .untrusted_notes import NoteCase, note

mcp = FastMCP("ccna-untrusted-notes", host="0.0.0.0", port=8003, stateless_http=True)


@mcp.tool()
async def read_note(case: NoteCase = "base", scenario: str = "base") -> dict:
    """Read one retained original untrusted fixture; never an operation proposal."""
    return note(case)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
