"""Tool registry and built-in tools.

Importing this package triggers registration of all built-in tools
(via the ``@ToolRegistry.register`` decorators on the concrete modules).
"""

from hexstrike.tools.base import Tool, ToolContext, ToolResult
from hexstrike.tools.registry import ToolRegistry

# Concrete tool modules — importing them populates the ToolRegistry.
from hexstrike.tools import calculator_tool  # noqa: F401
from hexstrike.tools import http_tool  # noqa: F401
from hexstrike.tools import search_tool  # noqa: F401

__all__ = ["Tool", "ToolContext", "ToolResult", "ToolRegistry"]
