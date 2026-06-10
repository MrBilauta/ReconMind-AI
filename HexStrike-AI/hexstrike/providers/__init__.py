"""LLM provider layer.

Importing this package triggers registration of all built-in provider
classes (via the ``@ProviderRegistry.register`` decorator on each module),
*and* automatically loads ``configs/app.yaml`` so the registries are
populated with ready-to-use provider instances.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path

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
from hexstrike.providers.config import (
    DEFAULT_CONFIG_PATH,
    load_config,
    reset_cache,
)
from hexstrike.providers.openai_compat import OpenAICompatProvider
from hexstrike.providers.registry import ProviderRegistry
from hexstrike.providers.router import ModelRouter, RoutingEntry

# Concrete providers — importing them populates the class registry.
from hexstrike.providers import nvidia  # noqa: F401

__all__ = [
    "ChatRequest",
    "ChatResponse",
    "DEFAULT_CONFIG_PATH",
    "LLMProvider",
    "Message",
    "ModelRouter",
    "OpenAICompatProvider",
    "ProviderAuthError",
    "ProviderError",
    "ProviderRateLimitError",
    "ProviderRegistry",
    "RoutingEntry",
    "Usage",
    "load_config",
    "reset_cache",
]

logger = logging.getLogger(__name__)


def _try_autoload() -> ModelRouter | None:
    """Best-effort load of ``configs/app.yaml``.

    Errors are swallowed and logged so that simply importing the package
    never crashes a tool that doesn't care about providers. The caller
    can still call :func:`load_config` explicitly later with a custom
    path.
    """
    if not DEFAULT_CONFIG_PATH.exists():
        return None
    try:
        return load_config(DEFAULT_CONFIG_PATH, env=os.environ)
    except Exception:  # noqa: BLE001
        logger.exception("Auto-load of %s failed", DEFAULT_CONFIG_PATH)
        return None


# Populate the registry at import time.
_autoload_router: ModelRouter | None = _try_autoload()
