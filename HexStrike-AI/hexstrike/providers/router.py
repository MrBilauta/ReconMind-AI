"""Model router.

Given a model name like ``"nvidia:qwen3-coder-480b-a35b-instruct"`` or
``"qwen3-coder-480b-a35b-instruct"`` (in which case the default provider is
used), :class:`ModelRouter` returns the correct provider instance and
upstream model id.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

from hexstrike.providers.base import ChatRequest, ChatResponse, LLMProvider
from hexstrike.providers.registry import ProviderRegistry

logger = logging.getLogger(__name__)


@dataclass
class RoutingEntry:
    """A single model -> (provider, upstream_id) mapping."""

    provider_name: str
    upstream_id: str


class ModelRouter:
    """Route a logical model name to a concrete provider + upstream id.

    A logical model name can be:

    * ``"<alias>"`` — looked up against the router's flat table, or against
      the default provider's catalogue if the alias is unknown to the router
      but known to the provider.
    * ``"<provider>:<model>"`` — explicit ``provider_name:model`` form.

    The router is cheap to construct; in production you usually build one
    at startup and reuse it.
    """

    def __init__(self, default_provider: str | None = None) -> None:
        self._default_provider = default_provider
        # alias -> RoutingEntry
        self._table: dict[str, RoutingEntry] = {}

    # ----- configuration -----

    def set_default_provider(self, name: str) -> None:
        self._default_provider = name

    @property
    def default_provider(self) -> str | None:
        return self._default_provider

    def add_model(
        self,
        alias: str,
        provider_name: str,
        upstream_id: str | None = None,
    ) -> None:
        """Register a single model under a given provider."""
        if upstream_id is None:
            upstream_id = alias
        self._table[alias] = RoutingEntry(provider_name=provider_name, upstream_id=upstream_id)
        logger.debug("router: %s -> %s:%s", alias, provider_name, upstream_id)

    def register_provider(
        self,
        provider_name: str,
        provider: LLMProvider | None = None,
    ) -> None:
        """Bulk-register every model the provider reports.

        If ``provider`` is omitted, a cached instance from
        :class:`ProviderRegistry` is used (and instantiated on demand).
        """
        if provider is None:
            provider = ProviderRegistry.get(provider_name)
        for model in provider.models():
            self.add_model(model, provider_name)

    # ----- lookup -----

    def _split(self, model: str) -> tuple[str | None, str]:
        if ":" in model:
            provider_part, _, model_part = model.partition(":")
            return provider_part, model_part
        return None, model

    def route(self, model: str) -> tuple[LLMProvider, str, str]:
        """Resolve a logical model name to ``(provider, upstream_id, alias)``.

        Raises :class:`KeyError` if no provider can serve the model.
        """
        explicit, alias = self._split(model)

        # 1. Explicit "<provider>:<model>" form.
        if explicit:
            provider = ProviderRegistry.get(explicit)
            upstream = alias
            if hasattr(provider, "resolve_model_id"):
                upstream = provider.resolve_model_id(alias)  # type: ignore[attr-defined]
            return provider, upstream, alias

        # 2. Router table hit.
        if alias in self._table:
            entry = self._table[alias]
            provider = ProviderRegistry.get(entry.provider_name)
            return provider, entry.upstream_id, alias

        # 3. Fall back to the default provider.
        if self._default_provider:
            provider = ProviderRegistry.get(self._default_provider)
            if alias in provider.models():
                upstream = alias
                if hasattr(provider, "resolve_model_id"):
                    upstream = provider.resolve_model_id(alias)  # type: ignore[attr-defined]
                return provider, upstream, alias

        # 4. Last resort: walk every registered provider.
        for prov_name in ProviderRegistry.all_classes():
            try:
                prov = ProviderRegistry.get(prov_name)
            except KeyError:
                continue
            if alias in prov.models():
                upstream = alias
                if hasattr(prov, "resolve_model_id"):
                    upstream = prov.resolve_model_id(alias)  # type: ignore[attr-defined]
                return prov, upstream, alias

        raise KeyError(
            f"No provider can serve model {alias!r}. "
            f"Default provider: {self._default_provider!r}. "
            f"Known providers: {sorted(ProviderRegistry.all_classes())}"
        )

    # ----- public API -----

    async def chat(self, request: ChatRequest) -> ChatResponse:
        """Resolve ``request.model`` and dispatch to the right provider."""
        provider, upstream_id, alias = self.route(request.model)
        # Make sure the upstream id (e.g. NIM id) is what we actually send.
        # For providers that translate in _payload (like NVIDIA), we leave
        # the original alias in place so they can translate; for everyone
        # else we substitute the canonical upstream id here.
        if not isinstance(provider, type(None)) and not hasattr(provider, "_payload"):
            request.model = upstream_id
        # Re-resolve for NIM-style providers (where _payload rewrites the model).
        # The provider's chat() will translate internally.
        return await provider.chat(request)

    def all_routes(self) -> dict[str, RoutingEntry]:
        return dict(self._table)
