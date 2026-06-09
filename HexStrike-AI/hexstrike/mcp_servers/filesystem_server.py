"""Example MCP server: filesystem access (sandboxed)."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from hexstrike.mcp_servers.base import MCPServer
from hexstrike.mcp_servers.registry import MCPRegistry


@MCPRegistry.register_class("filesystem")
class FilesystemMCPServer(MCPServer):
    """Exposes read/list operations over a sandboxed root directory."""

    def __init__(self, root: str = "./data/sandbox", **config: Any) -> None:
        super().__init__(name="filesystem", transport="stdio", **config)
        self.root = Path(root).resolve()

    async def connect(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    def _safe(self, path: str) -> Path:
        full = (self.root / path).resolve()
        if not str(full).startswith(str(self.root)):
            raise PermissionError(f"Path escapes sandbox: {path}")
        return full

    async def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": "fs_read", "description": "Read a file (utf-8)"},
            {"name": "fs_list", "description": "List directory entries"},
        ]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        if name == "fs_read":
            return self._safe(arguments["path"]).read_text(encoding="utf-8")
        if name == "fs_list":
            return sorted(os.listdir(self._safe(arguments["path"])))
        raise ValueError(f"Unknown tool: {name}")

    async def list_resources(self) -> list[dict[str, Any]]:
        return [{"uri": f"file://{self.root}", "name": "sandbox-root"}]
