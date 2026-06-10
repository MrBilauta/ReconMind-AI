"""Tool registry and built-in tools.

Importing this package triggers registration of all built-in tools
(via the ``@ToolRegistry.register`` decorators on the concrete modules).
"""

# Concrete tool modules — importing them populates the ToolRegistry.
from hexstrike.tools import (
    calculator_tool,  # noqa: F401
    http_tool,  # noqa: F401
    search_tool,  # noqa: F401
)
from hexstrike.tools.base import Tool, ToolContext, ToolResult
from hexstrike.tools.registry import ToolRegistry

__all__ = ["Tool", "ToolContext", "ToolRegistry", "ToolResult"]
