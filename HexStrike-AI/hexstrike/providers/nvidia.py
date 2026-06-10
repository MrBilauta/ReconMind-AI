"""NVIDIA NIM LLM provider.

NVIDIA NIM (NVIDIA Inference Microservice) exposes an OpenAI-compatible
``/v1/chat/completions`` endpoint at ``https://integrate.api.nvidia.com/v1``.
You authenticate with a key read from the ``NVIDIA_API_KEY`` environment
variable (or passed to the constructor).

See https://docs.api.nvidia.com/ for the latest model list. The set of models
we register by default is curated below.
"""

from __future__ import annotations

import os
from typing import Any

from hexstrike.providers.base import ChatRequest
from hexstrike.providers.openai_compat import OpenAICompatProvider
from hexstrike.providers.registry import ProviderRegistry

#: Default NIM chat-completions base URL.
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"

#: Default curated catalogue of models available on NVIDIA NIM.
#: The keys are user-facing aliases; the values are the upstream model IDs.
NVIDIA_DEFAULT_MODELS: dict[str, str] = {
    # Qwen3 Coder — huge MoE coding model.
    "qwen3-coder-480b-a35b-instruct": "qwen/qwen3-coder-480b-a35b-instruct",
    # DeepSeek family.
    "deepseek-v3": "deepseek-ai/deepseek-v3",
    "deepseek-r1": "deepseek-ai/deepseek-r1",
    # Meta Llama 3.3 70B Instruct.
    "llama-3.3-70b-instruct": "meta/llama-3.3-70b-instruct",
}


@ProviderRegistry.register("nvidia")
class NVIDIAProvider(OpenAICompatProvider):
    """Provider for NVIDIA NIM (OpenAI-compatible)."""

    name = "nvidia"
    default_base_url = NVIDIA_BASE_URL

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout: float = 60.0,
        models: dict[str, str] | None = None,
        **config: Any,
    ) -> None:
        super().__init__(
            api_key=api_key or os.environ.get("NVIDIA_API_KEY"),
            base_url=base_url or os.environ.get("NVIDIA_BASE_URL", NVIDIA_BASE_URL),
            timeout=timeout,
            **config,
        )
        #: alias -> upstream model id
        self._models: dict[str, str] = dict(models or NVIDIA_DEFAULT_MODELS)

    # ----- LLMProvider interface -----

    def models(self) -> list[str]:
        return list(self._models.keys())

    def resolve_model_id(self, alias: str) -> str:
        """Translate a user-facing alias into the upstream model id."""
        if alias in self._models:
            return self._models[alias]
        # Allow callers to pass the raw upstream id straight through.
        if alias in self._models.values():
            return alias
        return alias

    def add_model(self, alias: str, upstream_id: str) -> None:
        """Register an additional model alias at runtime."""
        self._models[alias] = upstream_id

    # ----- internals -----

    def _payload(self, request: ChatRequest) -> dict[str, Any]:
        # Translate alias -> upstream id at request time.
        request.model = self.resolve_model_id(request.model)
        return super()._payload(request)
