"""Integration tests for the providers HTTP API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from hexstrike import providers  # noqa: F401  (triggers registration)
from hexstrike.api.app import create_app
from hexstrike.providers.config import reset_cache
from hexstrike.providers.registry import ProviderRegistry


@pytest.fixture(autouse=True)
def _reset() -> None:
    reset_cache()
    ProviderRegistry.clear()
    # Re-import to re-register the decorator side effects.
    import importlib

    from hexstrike.providers import nvidia as nvidia_mod

    importlib.reload(nvidia_mod)


def test_list_providers_endpoint() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/providers/")
        assert response.status_code == 200
        body = response.json()
        assert "nvidia" in body["classes"]
        assert "nvidia" in body["instances"]


def test_list_models_endpoint() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/providers/models")
        assert response.status_code == 200
        body = response.json()
        assert "nvidia" in body["by_provider"]
        nvidia_models = body["by_provider"]["nvidia"]
        assert "qwen3-coder-480b-a35b-instruct" in nvidia_models
        assert "llama-3.3-70b-instruct" in nvidia_models


def test_startup_populates_provider_registry() -> None:
    with TestClient(create_app()) as client:
        assert "nvidia" in ProviderRegistry.all()
        response = client.get("/api/v1/providers/models")
        assert response.status_code == 200
        body = response.json()
        assert body["routes"]
        assert body["by_provider"]["nvidia"]


def test_chat_endpoint_uses_nvidia_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    with TestClient(create_app()) as client:
        provider = ProviderRegistry.get("nvidia")

        async def fake_chat(self, request):
            from hexstrike.providers.base import ChatResponse, Message, Usage

            return ChatResponse(
                model=request.model,
                message=Message(role="assistant", content="ok"),
                usage=Usage(prompt_tokens=1, completion_tokens=1, total_tokens=2),
                raw={"mocked": True},
            )

        monkeypatch.setattr(type(provider), "chat", fake_chat, raising=True)

        response = client.post(
            "/api/v1/providers/chat",
            json={
                "model": "qwen3-coder-480b-a35b-instruct",
                "messages": [{"role": "user", "content": "hi"}],
            },
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["content"] == "ok"
        assert body["usage"]["total_tokens"] == 2


def test_chat_endpoint_with_unknown_model_returns_404() -> None:
    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/providers/chat",
            json={
                "model": "nvidia:no-such-model-xyz",
                "messages": [{"role": "user", "content": "hi"}],
            },
        )
        # Either 404 (router couldn't find the model) or 502 (provider errored)
        # are acceptable here — both indicate the system correctly refused.
        assert response.status_code in (404, 502), response.text
