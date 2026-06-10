"""Configuration loader for ``configs/app.yaml``.

Reads the YAML config file, instantiates the configured provider classes,
populates the :class:`ProviderRegistry`, and seeds the :class:`ModelRouter`.

The function is **idempotent**: calling it a second time is a no-op
(the same :class:`ModelRouter` instance is returned) so the FastAPI
lifespan and a manual CLI invocation don't fight over the registry.
"""

from __future__ import annotations

import importlib
import logging
import os
from pathlib import Path
from typing import Any

import yaml

from hexstrike.providers.base import LLMProvider
from hexstrike.providers.registry import ProviderRegistry
from hexstrike.providers.router import ModelRouter

logger = logging.getLogger(__name__)

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = _PROJECT_ROOT / "configs" / "app.yaml"

# Module-level cache of the last-loaded router. Keyed by absolute path so
# different config files yield different routers.
_router_cache: dict[str, ModelRouter] = {}


def _resolve_config_path(path: str | Path) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate.resolve()
    return (_PROJECT_ROOT / candidate).resolve()


def _import_provider_class(dotted: str) -> type[LLMProvider]:
    """Import a provider class from a ``module:Class`` string."""
    if ":" not in dotted:
        raise ValueError(
            f"Provider class spec must be 'module.path:ClassName', got {dotted!r}"
        )
    module_name, _, class_name = dotted.partition(":")
    module = importlib.import_module(module_name)
    cls = getattr(module, class_name, None)
    if cls is None or not isinstance(cls, type) or not issubclass(cls, LLMProvider):
        raise ValueError(
            f"Could not resolve provider class {dotted!r}; got {cls!r}"
        )
    return cls


def _instantiate_provider(
    *,
    name: str,
    spec: dict[str, Any],
    env: dict[str, str] | None = None,
) -> LLMProvider:
    """Instantiate one provider from a YAML spec."""
    env = env or dict(os.environ)
    cls = _import_provider_class(spec["class"])
    kwargs: dict[str, Any] = {
        "timeout": spec.get("timeout", 60.0),
    }
    # API key resolution order: explicit value > env var named "<NAME>_API_KEY"
    api_key = spec.get("api_key")
    if not api_key:
        env_key = f"{name.upper()}_API_KEY"
        api_key = env.get(env_key)
    if api_key:
        kwargs["api_key"] = api_key
    if spec.get("base_url"):
        kwargs["base_url"] = spec["base_url"]
    # Pass through any extra config keys
    for k, v in spec.items():
        if k in {"class", "enabled", "models", "api_key", "base_url", "timeout"}:
            continue
        kwargs[k] = v
    instance = cls(**kwargs)
    # Register the upstream-id -> alias mapping for providers that care
    if "models" in spec and hasattr(instance, "_models"):
        for alias, upstream in spec["models"].items():
            instance.add_model(alias, upstream)
    return instance


def _has_instances(*, default_name: str | None) -> bool:
    """Return True if the registry already has at least one *instance* we
    would have populated."""
    expected = {default_name} if default_name else set()
    expected.update(ProviderRegistry.all_classes().keys())
    return bool(set(ProviderRegistry.all().keys()) & expected)


def load_config(
    path: str | Path = DEFAULT_CONFIG_PATH,
    env: dict[str, str] | None = None,
    *,
    force: bool = False,
) -> ModelRouter:
    """Load ``configs/app.yaml``, build providers, and return a configured router.

    Idempotent: a second call for the same path returns the cached router
    unless ``force=True`` is passed.

    The function:
      1. Reads and parses the YAML file.
      2. For each provider under ``providers:`` (other than ``default``),
         instantiates the configured class and registers it in
         :class:`ProviderRegistry` (both class and instance).
      3. Constructs a :class:`ModelRouter` with the configured default
         provider, and adds every alias from the ``routing:`` block.
    """
    path = _resolve_config_path(path)
    cache_key = str(path)

    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    providers_block = data.get("providers") or {}
    default_name: str | None = providers_block.get("default")
    router = _router_cache.get(cache_key)
    if router is None or force:
        router = ModelRouter(default_provider=default_name)
    else:
        router.set_default_provider(default_name)
        router._table.clear()
    enabled: list[LLMProvider] = []

    for name, spec in providers_block.items():
        if name == "default":
            continue
        if not isinstance(spec, dict):
            continue
        if spec.get("enabled", True) is False:
            logger.info("Skipping disabled provider: %s", name)
            continue
        try:
            instance = _instantiate_provider(name=name, spec=spec, env=env)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to instantiate provider %s", name)
            continue
        ProviderRegistry.register_instance(instance, name=name)
        enabled.append(instance)

    for instance in enabled:
        router.register_provider(instance.name, provider=instance)

    # Apply the routing table (overrides / extra aliases).
    routing_block = data.get("routing") or {}
    for alias, spec in routing_block.items():
        if not isinstance(spec, dict):
            continue
        provider_name = spec.get("provider")
        model = spec.get("model", alias)
        if not provider_name:
            continue
        try:
            # Make sure the provider is registered (may have been skipped
            # by the block above if the user added a custom entry).
            ProviderRegistry.get(provider_name)
        except KeyError:
            logger.warning("Routing alias %r points at unknown provider %r", alias, provider_name)
            continue
        router.add_model(alias, provider_name=provider_name, upstream_id=model)

    _router_cache[cache_key] = router
    return router


def reset_cache() -> None:
    """Clear the cached router(s) (test-only helper)."""
    _router_cache.clear()
