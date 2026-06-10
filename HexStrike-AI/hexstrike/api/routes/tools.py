"""Tool invocation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from hexstrike.tools.base import ToolContext
from hexstrike.tools.registry import ToolRegistry

router = APIRouter()


@router.get("/")
async def list_tools() -> dict:
    return {"tools": list(ToolRegistry.all().keys())}


@router.post("/{name}/invoke")
async def invoke_tool(name: str, params: dict | None = None) -> dict:
    if name not in ToolRegistry.all():
        raise HTTPException(status_code=404, detail=f"Tool not found: {name}")
    result = await ToolRegistry.invoke(name, params or {}, context=ToolContext())
    return result.to_dict()
