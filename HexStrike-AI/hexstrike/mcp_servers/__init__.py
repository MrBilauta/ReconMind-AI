"""MCP (Model Context Protocol) server adapters.

Importing this package triggers registration of all built-in MCP server
classes (via the ``@MCPRegistry.register_class`` decorators).
"""

# Concrete MCP server modules — importing them populates the class registry.
from hexstrike.mcp_servers import (
    filesystem_server,  # noqa: F401
    git_server,  # noqa: F401
)
from hexstrike.mcp_servers.base import MCPClient, MCPServer, MCPServerInfo
from hexstrike.mcp_servers.registry import MCPRegistry

__all__ = ["MCPClient", "MCPRegistry", "MCPServer", "MCPServerInfo"]
