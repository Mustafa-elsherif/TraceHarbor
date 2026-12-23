"""MCP interface for offline, read-only experiment inspection."""

import json
from functools import lru_cache
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from .agent import DATA, audit, evaluate, BASE

server = FastMCP("BellBudget")
READ = ToolAnnotations(
    readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False
)


@lru_cache(maxsize=1)
def records():
    return json.loads(DATA.read_text())


@server.tool(annotations=READ)
def describe_streams() -> list[dict]:
    """Return archived metric names, unique sample counts and eligible window counts."""
    return [
        dict(name=r["name"], samples=r["n"], windows=len(r["events"]))
        for r in records()
    ]


@server.tool(annotations=READ)
def baseline(name: str) -> dict:
    """Read default MAD policy outcomes for one exact archived metric name."""
    found = [r for r in records() if r["name"] == name]
    if not found:
        raise ValueError("Choose a metric from describe_streams")
    return evaluate(found, BASE)


@server.tool(annotations=READ)
@lru_cache(maxsize=4)
def review_budget(budget: int = 12) -> dict:
    """Try 256 settings on peer streams, replay on excluded streams and flag failures."""
    return audit(records(), budget)


if __name__ == "__main__":
    server.run(transport="stdio")
