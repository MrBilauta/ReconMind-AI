"""Base classes for tools that agents can invoke."""

from __future__ import annotations

import abc
import time
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field


class ToolSchema(BaseModel):
    """JSON-Schema-style description of a tool's parameters."""

    name: str
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)


@dataclass
class ToolContext:
    """Per-invocation context for a tool."""

    user_id: str | None = None
    session_id: str | None = None
    sandbox: bool = True


@dataclass
class ToolResult:
    """Result returned by a tool."""

    success: bool
    output: Any = None
    error: str | None = None
    duration_ms: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "output": self.output,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }


class Tool(abc.ABC):
    """Abstract base class for tools."""

    name: str = "base"
    description: str = ""

    def __init__(self, **kwargs: Any) -> None:
        self.config: dict[str, Any] = kwargs

    @abc.abstractmethod
    async def execute(self, params: dict[str, Any], context: ToolContext) -> ToolResult:
        """Execute the tool with the given params."""

    def schema(self) -> ToolSchema:
        return ToolSchema(name=self.name, description=self.description)

    async def __call__(self, params: dict[str, Any], context: ToolContext) -> ToolResult:
        start = time.perf_counter()
        try:
            result = await self.execute(params, context)
        except Exception as exc:  # noqa: BLE001
            result = ToolResult(success=False, error=str(exc))
        result.duration_ms = (time.perf_counter() - start) * 1000
        return result
