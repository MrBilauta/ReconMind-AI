"""A simple HTTP-fetch tool."""

from __future__ import annotations

from typing import Any

import httpx

from hexstrike.tools.base import Tool, ToolContext, ToolResult
from hexstrike.tools.registry import ToolRegistry


@ToolRegistry.register("http")
class HTTPTool(Tool):
    """Performs HTTP GET/POST requests."""

    name = "http"
    description = "Perform HTTP requests (GET or POST) and return the response."

    async def execute(self, params: dict[str, Any], context: ToolContext) -> ToolResult:
        method = str(params.get("method", "GET")).upper()
        url = params["url"]
        headers = params.get("headers") or {}
        json_body = params.get("json")

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(method, url, headers=headers, json=json_body)
            return ToolResult(
                success=response.is_success,
                output={
                    "status_code": response.status_code,
                    "headers": dict(response.headers),
                    "body": response.text[:10_000],
                },
            )
