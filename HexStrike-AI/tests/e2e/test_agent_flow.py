"""End-to-end test: invoke an agent via the HTTP API."""

from __future__ import annotations

from fastapi.testclient import TestClient

from hexstrike.api.app import create_app


def test_research_agent_via_api() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/agents/research/invoke",
            json={"goal": "Summarize MCP"},
            headers={"X-Test": "1"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["success"] is True
        assert "MCP" in str(body["result"])
