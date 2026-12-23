"""Local read-only MCP tools for the fixed working-directory index."""
from functools import lru_cache
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from investigate import Evidence

mcp = FastMCP("TraceHarbor")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


@lru_cache(maxsize=1)
def source():
    return Evidence('trace.sqlite')


@mcp.tool(annotations=READ)
def list_alerts(limit: int = 10) -> list[dict]:
    """List up to 50 high-scoring test windows, ordered by normalized score."""
    return source().alerts(limit)


@mcp.tool(annotations=READ)
def window_history(service: str, region: str, minute: int) -> list[dict]:
    """Retrieve 16 consecutive aggregated windows ending at the selected minute."""
    return source().window(service,region,minute)


@mcp.tool(annotations=READ)
def investigate_alert(service: str, region: str, minute: int) -> dict:
    """Check the signal, training baseline and peers. Evidence cannot establish causality."""
    return source().investigate(service,region,minute)


if __name__ == "__main__":
    mcp.run(transport="stdio")
