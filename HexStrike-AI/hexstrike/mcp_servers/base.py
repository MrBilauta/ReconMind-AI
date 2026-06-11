"""Base classes and protocols for MCP server adapters."""

from __future__ import annotations

import abc
from dataclasses import dataclass, field
from typing import Any


@dataclass
class MCPServerInfo:
    """Metadata about a registered MCP server."""

    name: str
    version: str
    transport: str  # "stdio" | "sse" | "websocket" | "http"
    description: str = ""
    capabilities: list[str] = field(default_factory=list)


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

    async def list_prompts(self) -> list[dict[str, Any]]:
        """Return prompts exposed by this server."""
        return []

    async def check_health(self) -> dict[str, Any]:
        """Perform a connection health check and calculate latency."""
        import time
        if not self._connected:
            return {"healthy": False, "latency_ms": 0.0, "details": "Not connected"}
        
        start_time = time.perf_counter()
        try:
            # Ping by listing tools
            await self.list_tools()
            latency = (time.perf_counter() - start_time) * 1000
            return {"healthy": True, "latency_ms": latency, "details": "Active"}
        except Exception as e:
            return {"healthy": False, "latency_ms": 0.0, "details": str(e)}

    @property
    def is_connected(self) -> bool:
        return self._connected

    def info(self) -> MCPServerInfo:
        # Determine capabilities based on configuration and class capabilities
        caps = []
        if hasattr(self, "list_tools"):
            caps.append("tools")
        if hasattr(self, "list_resources"):
            caps.append("resources")
        if hasattr(self, "list_prompts"):
            caps.append("prompts")

        return MCPServerInfo(
            name=self.name,
            version=self.version,
            transport=str(self.config.get("transport", "stdio")),
            description=str(self.config.get("description", "")),
            capabilities=caps,
        )


class MCPClient:
    """Thin client for invoking tools on a connected MCP server."""

    def __init__(self, server: MCPServer) -> None:
        self.server = server

    async def __aenter__(self) -> MCPClient:
        await self.server.connect()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.server.disconnect()

    async def tools(self) -> list[dict[str, Any]]:
        return await self.server.list_tools()

    async def call(self, name: str, **arguments: Any) -> Any:
        return await self.server.call_tool(name, arguments)
