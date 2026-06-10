"""Registry for MCP servers and bulk lifecycle management."""

from __future__ import annotations

import logging
from typing import Type

from hexstrike.mcp_servers.base import MCPServer

logger = logging.getLogger(__name__)


class MCPRegistry:
    """Tracks MCP server classes and active connections."""

    _classes: dict[str, Type[MCPServer]] = {}
    _instances: dict[str, MCPServer] = {}

    @classmethod
    def register_class(cls, name: str | None = None) -> callable:
        """Class-decorator factory that registers an :class:`MCPServer` subclass."""

        def wrap(server_cls: Type[MCPServer]) -> Type[MCPServer]:
            key = name or server_cls.__name__
            cls._classes[key] = server_cls
            logger.debug("Registered MCP server class: %s", key)
            return server_cls

        return wrap

    @classmethod
    def add_instance(cls, server: MCPServer) -> None:
        cls._instances[server.name] = server
        logger.info("MCP server added: %s", server.name)

    @classmethod
    def get_class(cls, name: str) -> Type[MCPServer]:
        if name not in cls._classes:
            raise KeyError(f"MCP server class not registered: {name!r}")
        return cls._classes[name]

    @classmethod
    def get(cls, name: str) -> MCPServer:
        if name not in cls._instances:
            raise KeyError(f"MCP server not connected: {name!r}")
        return cls._instances[name]

    @classmethod
    def all_classes(cls) -> dict[str, Type[MCPServer]]:
        return dict(cls._classes)

    @classmethod
    def all(cls) -> dict[str, MCPServer]:
        return dict(cls._instances)

    @classmethod
    async def shutdown_all(cls) -> None:
        for server in list(cls._instances.values()):
            try:
                await server.disconnect()
            except Exception:  # noqa: BLE001
                logger.exception("Error disconnecting MCP server %s", server.name)
        cls._instances.clear()

    @classmethod
    def clear(cls) -> None:
        """Reset both maps (test-only helper)."""
        cls._classes.clear()
        cls._instances.clear()
