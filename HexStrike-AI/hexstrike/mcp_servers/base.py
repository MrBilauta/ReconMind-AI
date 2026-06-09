"""Base classes and protocols for MCP server adapters."""

from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Any


@dataclass
class MCPServerInfo:
    """Metadata about a registered MCP server."""

    name: str
    version: str
    transport: str  # "stdio" | "sse" | "websocket" | "http"
    description: str = ""
    capabilities: list[str] = None  # type: ignore[assignment]

    def __post_init__(self) -> None:
        if self.capabilities is None:
            self.capabilities = []


class MCPServer(abc.ABC):
    """Abstract base class for an MCP server integration."""

    def __init__(self, name: str, version: str = "0.1.0", **config: Any) -> None:
        self.name = name
        self.version = version
        self.config = config
        self._connected = False

    @abc.abstractmethod
    async def connect(self) -> None:
        """Establish connection to the MCP server."""

    @abc.abstractmethod
    async def disconnect(self) -> None:
        """Close the connection."""

    @abc.abstractmethod
    async def list_tools(self) -> list[dict[str, Any]]:
        """Return the list of tools exposed by this server."""

    @abc.abstractmethod
    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        """Invoke a tool on the server."""

    @abc.abstractmethod
    async def list_resources(self) -> list[dict[str, Any]]:
        """Return resources exposed by this server."""

    @property
    def is_connected(self) -> bool:
        return self._connected

    def info(self) -> MCPServerInfo:
        return MCPServerInfo(
            name=self.name,
            version=self.version,
            transport=self.config.get("transport", "stdio"),
            description=self.config.get("description", ""),
        )


class MCPClient:
    """Thin client for invoking tools on a connected MCP server."""

    def __init__(self, server: MCPServer) -> None:
        self.server = server

    async def __aenter__(self) -> "MCPClient":
        await self.server.connect()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.server.disconnect()

    async def tools(self) -> list[dict[str, Any]]:
        return await self.server.list_tools()

    async def call(self, name: str, **arguments: Any) -> Any:
        return await self.server.call_tool(name, arguments)
