"""Provider registry — tracks provider *classes* and live *instances*."""

from __future__ import annotations

import importlib
import logging
import sys
from typing import Type

from hexstrike.providers.base import LLMProvider

logger = logging.getLogger(__name__)


class ProviderRegistry:
    """In-memory registry of LLM provider classes and instances.

    Providers can be registered in two ways:

    * Class decorator (factory style)::

          @ProviderRegistry.register("nvidia")
          class NVIDIAProvider(LLMProvider): ...

    * Direct instance registration::

          ProviderRegistry.register_instance(NVIDIAProvider(api_key=...))

    Built-in providers are auto-registered when ``hexstrike.providers`` is
    imported (the package ``__init__`` triggers the decorators).
    """

    _classes: dict[str, Type[LLMProvider]] = {}
    _instances: dict[str, LLMProvider] = {}

    @classmethod
    def register(cls, name: str | None = None) -> callable:
        """Class-decorator factory that registers an :class:`LLMProvider` subclass."""

        def wrap(provider_cls: Type[LLMProvider]) -> Type[LLMProvider]:
            key = name or provider_cls.name or provider_cls.__name__.lower()
            if not key or not isinstance(key, str):
                raise ValueError(f"Invalid provider name: {key!r}")
            # Don't overwrite an already-registered class (idempotent imports).
            cls._classes.setdefault(key, provider_cls)
            logger.debug("Registered provider class: %s -> %s", key, provider_cls.__name__)
            return provider_cls

        return wrap

    @classmethod
    def register_instance(cls, provider: LLMProvider, name: str | None = None) -> LLMProvider:
        """Register an already-constructed provider instance."""
        key = name or provider.name
        if not key or not isinstance(key, str):
            raise ValueError(f"Invalid provider name: {key!r}")
        cls._classes.setdefault(key, type(provider))
        cls._instances[key] = provider
        logger.debug("Registered provider instance: %s", key)
        return provider

    @classmethod
    def get_class(cls, name: str) -> Type[LLMProvider]:
        if name not in cls._classes:
            raise KeyError(
                f"Provider class not registered: {name!r}. "
                f"Available: {sorted(cls._classes)}"
            )
        return cls._classes[name]

    @classmethod
    def get(cls, name: str) -> LLMProvider:
        if name not in cls._instances:
            raise KeyError(
                f"Provider not instantiated: {name!r}. "
                f"Available: {sorted(cls._instances)}"
            )
        return cls._instances[name]

    @classmethod
    def instantiate(cls, name: str, **kwargs) -> LLMProvider:
        """Construct a fresh provider of the given class."""
        provider_cls = cls.get_class(name)
        instance = provider_cls(**kwargs)
        # Cache the instance for future lookups.
        cls._instances.setdefault(name, instance)
        return instance

    @classmethod
    def all_classes(cls) -> dict[str, Type[LLMProvider]]:
        return dict(cls._classes)

    @classmethod
    def all(cls) -> dict[str, LLMProvider]:
        return dict(cls._instances)

    @classmethod
    def clear(cls) -> None:
        """Reset both maps (test-only helper)."""
        cls._classes.clear()
        cls._instances.clear()


def _bootstrap_builtin_providers() -> None:
    """Import built-in providers so decorator registration runs on direct imports."""
    module_name = "hexstrike.providers.nvidia"
    if module_name in sys.modules:
        return
    try:
        importlib.import_module(module_name)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to import built-in provider module: %s", module_name)


_bootstrap_builtin_providers()
