"""Integration tests for the FastAPI MCP endpoints."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from hexstrike.api.app import create_app


@pytest.fixture
def mcp_client() -> TestClient:
    return TestClient(create_app())


def test_list_mcp_classes_and_servers(mcp_client: TestClient) -> None:
    response = mcp_client.get("/api/v1/mcp/")
    assert response.status_code == 200
    body = response.json()
    assert "filesystem" in body["classes"]
    assert "git" in body["classes"]
    assert body["servers"] == []


def test_mcp_filesystem_connect_read_disconnect(mcp_client: TestClient) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "greeting.txt").write_text("hello world", encoding="utf-8")
        # Pre-set the root via env so the default FilesystemMCPServer() uses it.
        os.environ["HEXSTRIKE_FS_ROOT"] = tmp
        try:
            r = mcp_client.post("/api/v1/mcp/filesystem/connect")
            assert r.status_code == 200, r.text
            assert r.json()["connected"] is True

            r = mcp_client.get("/api/v1/mcp/filesystem/tools")
            assert r.status_code == 200
            names = {t["name"] for t in r.json()["tools"]}
            assert "fs_read" in names

            # Set the server's root manually for this isolated test.
            from hexstrike.mcp_servers.registry import MCPRegistry
            server = MCPRegistry.get("filesystem")
            from pathlib import Path as _P
            server.root = _P(tmp).resolve()

            r = mcp_client.post(
                "/api/v1/mcp/filesystem/call/fs_read",
                json={"path": "greeting.txt"},
            )
            assert r.status_code == 200, r.text
            assert r.json()["result"] == "hello world"

            r = mcp_client.post("/api/v1/mcp/filesystem/disconnect")
            assert r.status_code == 200
            assert r.json()["connected"] is False
        finally:
            os.environ.pop("HEXSTRIKE_FS_ROOT", None)
            # Make sure the registry doesn't bleed into other tests
            from hexstrike.mcp_servers.registry import MCPRegistry
            MCPRegistry._instances.clear()
