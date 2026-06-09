"""Web search tool stub. Replace with a real provider in production."""

from __future__ import annotations

from typing import Any

from hexstrike.tools.base import Tool, ToolContext, ToolResult
from hexstrike.tools.registry import ToolRegistry


@ToolRegistry.register
class SearchTool(Tool):
    """Stub web search tool. Wire to your provider (Brave, Serp, Tavily, etc.)."""

    name = "search"
    description = "Search the web for a query and return top results."

    async def execute(self, params: dict[str, Any], context: ToolContext) -> ToolResult:
        query = params.get("query", "")
        # Real impl: call out to search provider here
        return ToolResult(
            success=True,
            output={"query": query, "results": [], "note": "stub implementation"},
        )
