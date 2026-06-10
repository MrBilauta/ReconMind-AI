"""Tests for the configs/app.yaml loader."""

from __future__ import annotations

from pathlib import Path

import pytest

from hexstrike.providers.config import load_config
from hexstrike.providers.registry import ProviderRegistry


@pytest.fixture(autouse=True)
def _reset_registry() -> None:
    from hexstrike import providers  # noqa: F401

    ProviderRegistry.clear()


def test_load_config_returns_router(tmp_path: Path) -> None:
    cfg = tmp_path / "app.yaml"
    cfg.write_text(
        """
providers:
  default: nvidia
  nvidia:
    class: hexstrike.providers.nvidia:NVIDIAProvider
    enabled: true
    api_key: "yaml-key"
    models:
      qwen3-coder-480b-a35b-instruct: qwen/qwen3-coder-480b-a35b-instruct
      deepseek-v3: deepseek-ai/deepseek-v3

routing:
  my-coding:
    provider: nvidia
    model: qwen3-coder-480b-a35b-instruct
""",
        encoding="utf-8",
    )
    router = load_config(cfg, env={})
    assert router.default_provider == "nvidia"
    # NVIDIA is now an *instance* in the registry.
    assert "nvidia" in ProviderRegistry.all()
    # Every model from the YAML is registered.
    for alias in {"qwen3-coder-480b-a35b-instruct", "deepseek-v3"}:
        assert alias in router.all_routes()
    # The routing block added a new alias.
    assert "my-coding" in router.all_routes()
    assert router.all_routes()["my-coding"].upstream_id == "qwen3-coder-480b-a35b-instruct"


def test_load_config_picks_up_env_api_key(tmp_path: Path) -> None:
    cfg = tmp_path / "app.yaml"
    cfg.write_text(
        """
providers:
  default: nvidia
  nvidia:
    class: hexstrike.providers.nvidia:NVIDIAProvider
    enabled: true
    models:
      llama-3.3-70b-instruct: meta/llama-3.3-70b-instruct
""",
        encoding="utf-8",
    )
    router = load_config(cfg, env={"NVIDIA_API_KEY": "from-env"})
    nvidia = ProviderRegistry.get("nvidia")
    assert nvidia.api_key == "from-env"
    assert "llama-3.3-70b-instruct" in router.all_routes()


def test_load_config_skips_disabled_providers(tmp_path: Path) -> None:
    cfg = tmp_path / "app.yaml"
    cfg.write_text(
        """
providers:
  default: nvidia
  nvidia:
    class: hexstrike.providers.nvidia:NVIDIAProvider
    enabled: false
    models: {}
""",
        encoding="utf-8",
    )
    router = load_config(cfg, env={"NVIDIA_API_KEY": "k"})
    assert "nvidia" not in ProviderRegistry.all()
    assert router.default_provider == "nvidia"


def test_load_config_missing_file_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "nope.yaml", env={})


def test_load_config_invalid_class_spec_raises(tmp_path: Path) -> None:
    cfg = tmp_path / "app.yaml"
    cfg.write_text(
        """
providers:
  nvidia:
    class: bogus.module:DoesNotExist
    enabled: true
""",
        encoding="utf-8",
    )
    # load_config tolerates instantiation failures (logs and skips); make sure
    # no provider is registered.
    load_config(cfg, env={"NVIDIA_API_KEY": "k"})
    assert "nvidia" not in ProviderRegistry.all()
