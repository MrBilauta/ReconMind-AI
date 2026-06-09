"""Example MCP server: git operations."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from hexstrike.mcp_servers.base import MCPServer
from hexstrike.mcp_servers.registry import MCPRegistry


async def _run(cmd: list[str], cwd: Path) -> str:
    proc = await asyncio.create_subprocess_exec(
        *cmd, cwd=cwd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    stdout, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"git command failed: {stderr.decode().strip()}")
    return stdout.decode().strip()


@MCPRegistry.register_class("git")
class GitMCPServer(MCPServer):
    """Exposes a small set of read-only git operations."""

    def __init__(self, repo_path: str = ".", **config: Any) -> None:
        super().__init__(name="git", transport="stdio", **config)
        self.repo_path = Path(repo_path).resolve()

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def list_tools(self) -> list[dict[str, Any]]:
        return [
            {"name": "git_status", "description": "Show repo status"},
            {"name": "git_log", "description": "Show last N commits"},
            {"name": "git_diff", "description": "Show working diff"},
        ]

    async def call_tool(self, name: str, arguments: dict[str, Any]) -> Any:
        if name == "git_status":
            return await _run(["git", "status", "--porcelain"], self.repo_path)
        if name == "git_log":
            n = int(arguments.get("n", 10))
            return await _run(["git", "log", f"-n{n}", "--oneline"], self.repo_path)
        if name == "git_diff":
            return await _run(["git", "diff"], self.repo_path)
        raise ValueError(f"Unknown tool: {name}")

    async def list_resources(self) -> list[dict[str, Any]]:
        return [{"uri": f"git://{self.repo_path}", "name": "repo"}]
