"""MCP (Model Context Protocol) server adapters.

Importing this package triggers registration of all built-in MCP server
classes (via the ``@MCPRegistry.register_class`` decorators).
"""

from hexstrike.mcp_servers.base import MCPServer, MCPClient, MCPServerInfo
from hexstrike.mcp_servers.registry import MCPRegistry

# Concrete MCP server modules — importing them populates the class registry.
from hexstrike.mcp_servers import filesystem_server  # noqa: F401
from hexstrike.mcp_servers import git_server  # noqa: F401

__all__ = ["MCPServer", "MCPClient", "MCPServerInfo", "MCPRegistry"]
