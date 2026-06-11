"""MCP server management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from hexstrike.mcp_servers.registry import MCPRegistry

router = APIRouter()


@router.get("/")
async def list_servers() -> dict:
    """List all *registered* MCP server classes and *connected* instances."""
    return {
        "classes": sorted(MCPRegistry.all_classes().keys()),
        "servers": [
            {"name": s.name, "version": s.version, "connected": s.is_connected}
            for s in MCPRegistry.all().values()
        ],
    }


@router.post("/{name}/connect")
async def connect_server(name: str) -> dict:
    """Connect an MCP server by class name (instantiates with no args)."""
    try:
        server_cls = MCPRegistry.get_class(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    server = server_cls()
    await server.connect()
    MCPRegistry.add_instance(server)
    return {"name": server.name, "version": server.version, "connected": server.is_connected}


@router.post("/{name}/disconnect")
async def disconnect_server(name: str) -> dict:
    server = MCPRegistry.get(name)
    await server.disconnect()
    return {"name": server.name, "connected": server.is_connected}


@router.get("/{name}/tools")
async def list_server_tools(name: str) -> dict:
    try:
        server = MCPRegistry.get(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"server": name, "tools": await server.list_tools()}


@router.post("/{name}/call/{tool}")
async def call_server_tool(name: str, tool: str, arguments: dict | None = None) -> dict:
    try:
        server = MCPRegistry.get(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"result": await server.call_tool(tool, arguments or {})}


@router.get("/{name}/health")
async def check_server_health(name: str) -> dict:
    try:
        server = MCPRegistry.get(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return await server.check_health()


@router.get("/{name}/prompts")
async def list_server_prompts(name: str) -> dict:
    try:
        server = MCPRegistry.get(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"server": name, "prompts": await server.list_prompts()}


@router.get("/{name}/resources")
async def list_server_resources(name: str) -> dict:
    try:
        server = MCPRegistry.get(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"server": name, "resources": await server.list_resources()}
