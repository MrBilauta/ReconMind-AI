"""Integration tests for the FastAPI agent endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from hexstrike.api.app import create_app


def test_list_agents_endpoint() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/agents/")
        assert response.status_code == 200
        body = response.json()
        assert "research" in body["agents"]
        assert "code" in body["agents"]


def test_invoke_research_agent_via_api() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/agents/research/invoke",
            json={"goal": "Explain MCP briefly"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["success"] is True
        assert "Explain MCP briefly" in str(body["result"])


def test_invoke_code_agent_via_api() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/agents/code/invoke",
            json={"goal": "Write a hello-world function"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["success"] is True
        assert "hello-world" in str(body["result"])


def test_invoke_unknown_agent_returns_404() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/agents/no-such-agent/invoke",
            json={"goal": "anything"},
        )
        assert response.status_code == 404
