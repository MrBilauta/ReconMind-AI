"""Tests for the MCP server registry and built-in server classes."""

from __future__ import annotations

import pytest

from hexstrike.mcp_servers.registry import MCPRegistry


def test_builtin_mcp_classes_are_registered() -> None:
    from hexstrike import mcp_servers  # noqa: F401

    classes = set(MCPRegistry.all_classes().keys())
    assert {"filesystem", "git"}.issubset(classes), classes


def test_mcp_registry_get_class() -> None:
    from hexstrike import mcp_servers  # noqa: F401
    from hexstrike.mcp_servers.filesystem_server import FilesystemMCPServer

    cls = MCPRegistry.get_class("filesystem")
    assert cls is FilesystemMCPServer


def test_mcp_get_class_unknown_raises() -> None:
    with pytest.raises(KeyError):
        MCPRegistry.get_class("nope")


@pytest.mark.asyncio
async def test_filesystem_mcp_server_lifecycle(tmp_path) -> None:
    """End-to-end: connect, list, read, disconnect."""
    from hexstrike.mcp_servers.filesystem_server import FilesystemMCPServer

    (tmp_path / "hello.txt").write_text("hi", encoding="utf-8")
    server = FilesystemMCPServer(root=str(tmp_path))
    await server.connect()
    try:
        tools = await server.list_tools()
        assert {t["name"] for t in tools} == {"fs_read", "fs_list"}

        content = await server.call_tool("fs_read", {"path": "hello.txt"})
        assert content == "hi"

        entries = await server.call_tool("fs_list", {"path": "."})
        assert "hello.txt" in entries
    finally:
        await server.disconnect()
    assert server.is_connected is False


@pytest.mark.asyncio
async def test_filesystem_mcp_server_sandbox_escape(tmp_path) -> None:
    """Paths that resolve outside the sandbox must be rejected."""
    from hexstrike.mcp_servers.filesystem_server import FilesystemMCPServer

    server = FilesystemMCPServer(root=str(tmp_path))
    await server.connect()
    try:
        with pytest.raises(PermissionError):
            await server.call_tool("fs_read", {"path": "..\\..\\etc\\passwd"})
    finally:
        await server.disconnect()
