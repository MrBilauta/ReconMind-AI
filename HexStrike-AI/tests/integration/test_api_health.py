"""Integration tests for the FastAPI health endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from hexstrike.api.app import create_app


def test_health_endpoint() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"
        assert "version" in body
