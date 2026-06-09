"""MCP server management endpoints."""

from __future__ import annotations

from fastapi import APIRouter

from hexstrike.mcp_servers.registry import MCPRegistry

router = APIRouter()


@router.get("/")
async def list_servers() -> dict:
    """List all active MCP server connections."""
    return {
        "servers": [
            {"name": s.name, "version": s.version, "connected": s.is_connected}
            for s in MCPRegistry.all().values()
        ]
    }


@router.get("/{name}/tools")
async def list_server_tools(name: str) -> dict:
    """List tools exposed by a connected MCP server."""
    server = MCPRegistry.get(name)
    return {"server": name, "tools": await server.list_tools()}


@router.post("/{name}/call/{tool}")
async def call_server_tool(name: str, tool: str, arguments: dict | None = None) -> dict:
    """Invoke a tool on a connected MCP server."""
    server = MCPRegistry.get(name)
    return {"result": await server.call_tool(tool, arguments or {})}
