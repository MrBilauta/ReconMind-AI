"""Base abstractions for LLM providers.

A *provider* is anything that can turn a list of chat messages into a model
response. Concrete providers (OpenAI, NVIDIA NIM, Anthropic, …) subclass
:class:`LLMProvider` and implement :meth:`chat` and :meth:`stream` (optional).

Providers are discovered and instantiated by :class:`ProviderRegistry` and
selected for a given model by :class:`ModelRouter`.
"""

from __future__ import annotations

import abc
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

# ---------- value types ----------


@dataclass
class Message:
    """A single chat message."""

    role: str  # "system" | "user" | "assistant" | "tool"
    content: str
    name: str | None = None
    tool_call_id: str | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.name is not None:
            d["name"] = self.name
        if self.tool_call_id is not None:
            d["tool_call_id"] = self.tool_call_id
        if self.extra:
            d.update(self.extra)
        return d


@dataclass
class ChatRequest:
    """Standardised chat-completion request."""

    model: str
    messages: list[Message]
    temperature: float = 0.7
    top_p: float = 1.0
    max_tokens: int | None = None
    stop: list[str] | None = None
    tools: list[dict[str, Any]] | None = None
    extra: dict[str, Any] = field(default_factory=dict)


@dataclass
class Usage:
    """Token usage reported by the provider."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


@dataclass
class ChatResponse:
    """Standardised chat-completion response."""

    model: str
    message: Message
    usage: Usage = field(default_factory=Usage)
    finish_reason: str = "stop"
    raw: dict[str, Any] = field(default_factory=dict)

    @property
    def content(self) -> str:
        return self.message.content


# ---------- exceptions ----------


class ProviderError(RuntimeError):
    """Base class for provider errors."""


class ProviderAuthError(ProviderError):
    """Authentication with the provider failed (missing/invalid key)."""


class ProviderRateLimitError(ProviderError):
    """Provider returned a 429 / rate-limit response."""


# ---------- abstract base ----------


class LLMProvider(abc.ABC):
    """Abstract base class for all LLM providers.

    Subclasses must implement :meth:`name`, :meth:`models`, and :meth:`chat`.
    They should also set :attr:`default_base_url` if they talk to a remote
    OpenAI-compatible endpoint.
    """

    #: Logical provider name (e.g. "nvidia", "openai", "anthropic").
    name: str = "base"

    #: Default base URL for the provider's chat-completions endpoint.
    default_base_url: str = ""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
        **config: Any,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url or self.default_base_url
        self.timeout = timeout
        self.config = config

    # ----- introspection -----

    @abc.abstractmethod
    def models(self) -> list[str]:
        """Return the list of model identifiers this provider supports."""

    def supports(self, model: str) -> bool:
        """Return True if this provider can serve the given model name."""
        return model in self.models()

    # ----- core API -----

    @abc.abstractmethod
    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Run a non-streaming chat completion."""

    async def stream(self, request: ChatRequest) -> AsyncIterator[str]:
        """Stream a chat completion, yielding content deltas.

        The default implementation falls back to a single :meth:`chat` call.
        Providers that support real streaming should override.
        """
        response = await self.chat(request)
        yield response.content

    # ----- helpers -----

    def __repr__(self) -> str:  # pragma: no cover - trivial
        return f"<{self.__class__.__name__} name={self.name!r} base_url={self.base_url!r}>"
