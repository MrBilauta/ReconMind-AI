"""Tool registry for dynamic discovery and invocation."""

from __future__ import annotations

import asyncio
import logging
from typing import Type

from hexstrike.core.config import get_settings
from hexstrike.tools.base import Tool, ToolContext, ToolResult

logger = logging.getLogger(__name__)


class ToolRegistry:
    """Thread-safe registry of available tools."""

    _tools: dict[str, Tool] = {}
    _semaphore: asyncio.Semaphore | None = None

    @classmethod
    def _get_sem(cls) -> asyncio.Semaphore:
        if cls._semaphore is None:
            cls._semaphore = asyncio.Semaphore(get_settings().tools_max_concurrent)
        return cls._semaphore

    @classmethod
    def register(cls, tool: Tool) -> Tool:
        cls._tools[tool.name] = tool
        logger.debug("Registered tool: %s", tool.name)
        return tool

    @classmethod
    def get(cls, name: str) -> Tool:
        if name not in cls._tools:
            raise KeyError(f"Tool not registered: {name!r}. Available: {list(cls._tools)}")
        return cls._tools[name]

    @classmethod
    def all(cls) -> dict[str, Tool]:
        return dict(cls._tools)

    @classmethod
    async def invoke(
        cls, name: str, params: dict, context: ToolContext | None = None
    ) -> ToolResult:
        """Invoke a tool by name, respecting concurrency limits."""
        tool = cls.get(name)
        ctx = context or ToolContext()
        sem = cls._get_sem()
        async with sem:
            return await tool(params, ctx)
