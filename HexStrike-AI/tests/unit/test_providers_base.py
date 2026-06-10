"""Tests for the provider base abstractions and value types."""

from __future__ import annotations

import pytest

from hexstrike.providers.base import (
    ChatRequest,
    LLMProvider,
    Message,
    ProviderAuthError,
    ProviderError,
)


class _DummyProvider(LLMProvider):
    name = "dummy"
    default_base_url = "https://dummy.example/v1"

    def __init__(self, **kw) -> None:
        super().__init__(**kw)
        self.calls: list[ChatRequest] = []

    def models(self) -> list[str]:
        return ["dummy-1", "dummy-2"]

    async def chat(self, request: ChatRequest):  # type: ignore[override]
        from hexstrike.providers.base import ChatResponse

        self.calls.append(request)
        return ChatResponse(
            model=request.model,
            message=Message(role="assistant", content=f"echo: {request.messages[-1].content}"),
        )


def test_message_to_dict_minimal() -> None:
    m = Message(role="user", content="hi")
    assert m.to_dict() == {"role": "user", "content": "hi"}


def test_message_to_dict_with_name_and_extras() -> None:
    m = Message(role="tool", content="r", name="calc", tool_call_id="abc", extra={"x": 1})
    d = m.to_dict()
    assert d["role"] == "tool"
    assert d["name"] == "calc"
    assert d["tool_call_id"] == "abc"
    assert d["x"] == 1


def test_dummy_provider_supports_and_models() -> None:
    p = _DummyProvider(api_key="k")
    assert "dummy-1" in p.models()
    assert p.supports("dummy-1") is True
    assert p.supports("nope") is False


@pytest.mark.asyncio
async def test_dummy_provider_chat_records_call() -> None:
    p = _DummyProvider(api_key="k")
    req = ChatRequest(
        model="dummy-1",
        messages=[Message(role="user", content="hello")],
    )
    resp = await p.chat(req)
    assert resp.content == "echo: hello"
    assert p.calls[0].model == "dummy-1"


def test_openai_compat_requires_api_key() -> None:
    """``OpenAICompatProvider.chat`` must refuse to call the API without a key."""
    from hexstrike.providers.openai_compat import OpenAICompatProvider

    class _NoKeyProvider(OpenAICompatProvider):
        name = "nokey"
        default_base_url = "https://nokey.example/v1"

        def models(self) -> list[str]:
            return ["x"]

    p = _NoKeyProvider()  # no api_key
    import asyncio

    with pytest.raises(ProviderAuthError):
        asyncio.run(
            p.chat(ChatRequest(model="x", messages=[Message(role="user", content="x")]))
        )
