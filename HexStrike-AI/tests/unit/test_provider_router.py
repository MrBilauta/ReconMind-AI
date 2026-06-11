"""Tests for the model router."""

from __future__ import annotations

from typing import Any
import pytest

from hexstrike.providers.base import ChatRequest, Message
from hexstrike.providers.nvidia import NVIDIAProvider
from hexstrike.providers.registry import ProviderRegistry
from hexstrike.providers.router import ModelRouter


@pytest.fixture(autouse=True)
def _reset_registry() -> None:
    """Make sure each test starts from a clean provider-registry state."""
    from hexstrike import providers  # noqa: F401

    ProviderRegistry.clear()
    # Re-register built-in classes by re-importing the module.
    import importlib

    from hexstrike.providers import nvidia as nvidia_mod

    importlib.reload(nvidia_mod)


def _instantiate_nvidia() -> NVIDIAProvider:
    p = NVIDIAProvider(api_key="test")
    ProviderRegistry.register_instance(p, name="nvidia")
    return p


def test_explicit_provider_prefix_routes_correctly() -> None:
    _instantiate_nvidia()
    router = ModelRouter()
    provider, upstream, alias = router.route("nvidia:qwen3-coder-480b-a35b-instruct")
    assert provider.name == "nvidia"
    assert upstream == "qwen/qwen3-coder-480b-a35b-instruct"
    assert alias == "qwen3-coder-480b-a35b-instruct"


def test_default_provider_resolves_known_model() -> None:
    _instantiate_nvidia()
    router = ModelRouter(default_provider="nvidia")
    provider, upstream, alias = router.route("llama-3.3-70b-instruct")
    assert provider.name == "nvidia"
    assert upstream == "meta/llama-3.3-70b-instruct"
    assert alias == "llama-3.3-70b-instruct"


def test_router_table_overrides_default() -> None:
    _instantiate_nvidia()
    router = ModelRouter(default_provider="nvidia")
    # "code-agent" is not a real model, but add it explicitly
    router.add_model("code-agent", provider_name="nvidia", upstream_id="qwen3-coder-480b-a35b-instruct")
    provider, upstream, alias = router.route("code-agent")
    assert provider.name == "nvidia"
    assert upstream == "qwen3-coder-480b-a35b-instruct"
    assert alias == "code-agent"


def test_unknown_model_raises_keyerror() -> None:
    _instantiate_nvidia()
    router = ModelRouter(default_provider="nvidia")
    with pytest.raises(KeyError):
        router.route("totally-unknown-model-xyz")


def test_register_provider_bulk_loads_models() -> None:
    p = _instantiate_nvidia()
    router = ModelRouter()
    router.register_provider("nvidia", provider=p)
    # Every model exposed by the provider should now be in the routing table.
    for m in p.models():
        assert m in router.all_routes()
        assert router.all_routes()[m].provider_name == "nvidia"


@pytest.mark.asyncio
async def test_router_chat_dispatches_to_correct_provider() -> None:
    """End-to-end: router dispatches a request to the NVIDIA provider.

    We swap in a recording subclass of OpenAICompatProvider so no real HTTP
    call is made.
    """
    from hexstrike.providers.openai_compat import OpenAICompatProvider

    class RecordingNim(OpenAICompatProvider):
        name = "nvidia"
        default_base_url = "https://rec.test/v1"

        def __init__(self) -> None:
            super().__init__(api_key="rec-key")
            self.last_url: str | None = None
            self.last_payload: dict | None = None

        def models(self) -> list[str]:
            return ["rec-model"]

        def _payload(self, request: ChatRequest) -> dict[str, Any]:
            request.model = self.resolve_model_id(request.model) if hasattr(self, "resolve_model_id") else request.model
            return super()._payload(request)

        async def _send(self, payload: dict) -> dict:  # type: ignore[override]
            self.last_payload = payload
            return {
                "id": "x",
                "model": payload["model"],
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}
                ],
                "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            }

        async def chat(self, request: ChatRequest):  # type: ignore[override]
            from hexstrike.providers.base import ChatResponse, Usage

            payload = self._payload(request)
            data = await self._send(payload)
            return ChatResponse(
                model=data["model"],
                message=__import__("hexstrike.providers.base", fromlist=["Message"]).Message(
                    role="assistant", content=data["choices"][0]["message"]["content"]
                ),
                usage=Usage(**data.get("usage", {})),
                finish_reason=data["choices"][0]["finish_reason"],
                raw=data,
            )

    # Hook in: monkey-patch the registry
    ProviderRegistry._classes["nvidia"] = RecordingNim  # type: ignore[assignment]
    ProviderRegistry._instances["nvidia"] = RecordingNim()  # type: ignore[assignment]
    try:
        router = ModelRouter(default_provider="nvidia")
        req = ChatRequest(
            model="nvidia:rec-model",
            messages=[Message(role="user", content="hello")],
        )
        response = await router.chat(req)
        assert response.content == "ok"
    finally:
        ProviderRegistry.clear()
