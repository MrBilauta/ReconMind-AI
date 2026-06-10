"""Tool registry for dynamic discovery and invocation.

The registry supports two usage styles:

* Class decorator (factory style)::

      @ToolRegistry.register("calculator")
      class CalculatorTool(Tool): ...

* Direct instance registration::

      ToolRegistry.register_instance(CalculatorTool())

In both cases the name is derived from the tool's ``name`` class attribute.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Type, Union

from hexstrike.core.config import get_settings
from hexstrike.tools.base import Tool, ToolContext, ToolResult

logger = logging.getLogger(__name__)

ToolLike = Union[Type[Tool], Tool]


class ToolRegistry:
    """Thread-safe registry of available tools."""

    _tools: dict[str, ToolLike] = {}
    _semaphore: asyncio.Semaphore | None = None

    @classmethod
    def _get_sem(cls) -> asyncio.Semaphore:
        if cls._semaphore is None:
            cls._semaphore = asyncio.Semaphore(get_settings().tools_max_concurrent)
        return cls._semaphore

    @classmethod
    def register(cls, name: str | None = None) -> callable:
        """Class-decorator factory that registers a :class:`Tool` subclass."""

        def wrap(tool_cls: Type[Tool]) -> Type[Tool]:
            key = name or tool_cls.name or tool_cls.__name__.lower()
            if not key or not isinstance(key, str):
                raise ValueError(f"Invalid tool name: {key!r}")
            cls._tools[key] = tool_cls
            logger.debug("Registered tool class: %s -> %s", key, tool_cls.__name__)
            return tool_cls

        return wrap

    @classmethod
    def register_instance(cls, tool: Tool, name: str | None = None) -> Tool:
        """Register an already-constructed tool instance."""
        key = name or tool.name or tool.__class__.__name__.lower()
        if not key or not isinstance(key, str):
            raise ValueError(f"Invalid tool name: {key!r}")
        cls._tools[key] = tool
        logger.debug("Registered tool instance: %s -> %s", key, tool.__class__.__name__)
        return tool

    @classmethod
    def get(cls, name: str) -> ToolLike:
        if name not in cls._tools:
            raise KeyError(
                f"Tool not registered: {name!r}. Available: {list(cls._tools)}"
            )
        return cls._tools[name]

    @classmethod
    def instantiate(cls, name: str) -> Tool:
        """Return a fresh tool instance for the given name."""
        entry = cls.get(name)
        if isinstance(entry, type):
            return entry()
        return entry.__class__()

    @classmethod
    def all(cls) -> dict[str, ToolLike]:
        return dict(cls._tools)

    @classmethod
    def clear(cls) -> None:
        """Reset the registry (test-only helper)."""
        cls._tools.clear()

    @classmethod
    async def invoke(
        cls, name: str, params: dict, context: ToolContext | None = None
    ) -> ToolResult:
        """Invoke a tool by name, respecting concurrency limits."""
        tool = cls.instantiate(name)
        ctx = context or ToolContext()
        sem = cls._get_sem()
        async with sem:
            return await tool(params, ctx)
