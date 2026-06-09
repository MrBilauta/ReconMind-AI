"""MCP filesystem server demo."""

from __future__ import annotations

import asyncio
from pathlib import Path

from hexstrike.mcp_servers.filesystem_server import FilesystemMCPServer


async def main() -> None:
    server = FilesystemMCPServer(root="./data/sandbox")
    await server.connect()
    try:
        # Seed a file in the sandbox
        Path("./data/sandbox/hello.txt").write_text("Hi from HexStrike MCP!", encoding="utf-8")

        tools = await server.list_tools()
        print("Tools:", tools)

        content = await server.call_tool("fs_read", {"path": "hello.txt"})
        print("Read:", content)
    finally:
        await server.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
