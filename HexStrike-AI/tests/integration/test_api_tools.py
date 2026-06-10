"""Integration tests for the FastAPI tool endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from hexstrike.api.app import create_app


def test_list_tools_endpoint() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/tools/")
        assert response.status_code == 200
        body = response.json()
        assert "calculator" in body["tools"]
        assert "http" in body["tools"]
        assert "search" in body["tools"]


def test_invoke_calculator_via_api() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/tools/calculator/invoke",
            json={"expression": "10 - 4"},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["success"] is True
        assert body["output"]["value"] == 6


def test_invoke_unknown_tool_returns_404() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/tools/nonexistent/invoke", json={"x": 1}
        )
        assert response.status_code == 404
