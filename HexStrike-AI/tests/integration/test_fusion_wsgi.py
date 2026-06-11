"""Integration tests for the Flask sub-app mounted via WSGIMiddleware."""

from __future__ import annotations

from fastapi.testclient import TestClient

from hexstrike.api.app import create_app


def test_fusion_wsgi_mount() -> None:
    with TestClient(create_app()) as client:
        # Check FastAPI health endpoint
        fastapi_response = client.get("/health")
        assert fastapi_response.status_code == 200
        assert fastapi_response.json()["status"] == "ok"

        # Check Flask WSGI sub-app health endpoint
        flask_response = client.get("/flask/api/process/health-check")
        assert flask_response.status_code == 200
        body = flask_response.json()
        assert "status" in body or "success" in body
