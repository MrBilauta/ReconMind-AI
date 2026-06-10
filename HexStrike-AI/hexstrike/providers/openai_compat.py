"""OpenAI-compatible chat-completions provider.

Many vendors (NVIDIA NIM, Groq, Together, llama.cpp's server, vLLM, etc.)
expose an OpenAI-compatible ``/v1/chat/completions`` endpoint. This module
provides a shared implementation that any of those vendors can subclass and
just point at a different ``base_url``/``models`` list.
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from hexstrike.providers.base import (
    ChatRequest,
    ChatResponse,
    LLMProvider,
    Message,
    ProviderAuthError,
    ProviderError,
    ProviderRateLimitError,
    Usage,
)

logger = logging.getLogger(__name__)


class OpenAICompatProvider(LLMProvider):
    """Talk to an OpenAI-compatible ``/v1/chat/completions`` HTTP endpoint."""

    default_base_url: str = "https://api.openai.com/v1"

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
        **config: Any,
    ) -> None:
        super().__init__(api_key=api_key, base_url=base_url, timeout=timeout, **config)
        # Lazily-built HTTP client (httpx.AsyncClient must be created in a
        # running event loop, so we do this on first use).
        self._client: httpx.AsyncClient | None = None

    # subclasses override these
    def models(self) -> list[str]:
        return []

    # ----- internals -----

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None or self._client.is_closed:
            headers = {"Content-Type": "application/json"}
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=self.timeout,
            )
        return self._client

    async def aclose(self) -> None:
        if self._client is not None and not self._client.is_closed:
            await self._client.aclose()
        self._client = None

    def _payload(self, request: ChatRequest) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": request.model,
            "messages": [m.to_dict() for m in request.messages],
            "temperature": request.temperature,
            "top_p": request.top_p,
            "stream": False,
        }
        if request.max_tokens is not None:
            payload["max_tokens"] = request.max_tokens
        if request.stop:
            payload["stop"] = request.stop
        if request.tools:
            payload["tools"] = request.tools
        # Provider-specific extras
        for k, v in request.extra.items():
            payload.setdefault(k, v)
        for k, v in self.config.items():
            payload.setdefault(k, v)
        return payload

    def _check_error(self, response: httpx.Response) -> None:
        if response.is_success:
            return
        status = response.status_code
        try:
            detail = response.json()
        except Exception:
            detail = {"text": response.text[:500]}
        msg = f"{self.name} API error {status}: {detail}"
        if status in (401, 403):
            raise ProviderAuthError(msg)
        if status == 429:
            raise ProviderRateLimitError(msg)
        raise ProviderError(msg)

    # ----- public API -----

    async def chat(self, request: ChatRequest) -> ChatResponse:
        if not self.api_key:
            raise ProviderAuthError(
                f"{self.name}: API key is not configured (set the appropriate env var)."
            )
        client = self._get_client()
        url = "/chat/completions"
        payload = self._payload(request)
        logger.debug("POST %s%s model=%s", self.base_url, url, request.model)
        try:
            response = await client.post(url, json=payload)
        except httpx.HTTPError as exc:
            raise ProviderError(f"HTTP request failed: {exc}") from exc
        self._check_error(response)
        data = response.json()

        choices = data.get("choices") or []
        if not choices:
            raise ProviderError(f"{self.name}: empty choices in response: {data}")
        first = choices[0]
        msg = first.get("message") or {}
        content = msg.get("content") or ""
        message = Message(
            role=str(msg.get("role", "assistant")),
            content=content,
            extra={k: v for k, v in msg.items() if k not in {"role", "content"}},
        )
        usage_data = data.get("usage") or {}
        usage = Usage(
            prompt_tokens=int(usage_data.get("prompt_tokens", 0)),
            completion_tokens=int(usage_data.get("completion_tokens", 0)),
            total_tokens=int(usage_data.get("total_tokens", 0)),
        )
        return ChatResponse(
            model=str(data.get("model", request.model)),
            message=message,
            usage=usage,
            finish_reason=str(first.get("finish_reason", "stop")),
            raw=data,
        )
