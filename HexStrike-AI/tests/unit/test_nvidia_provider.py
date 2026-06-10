"""Tests for the NVIDIA NIM provider and its model catalogue."""

from __future__ import annotations

import pytest

from hexstrike.providers.registry import ProviderRegistry


def test_nvidia_class_is_registered() -> None:
    assert "nvidia" in ProviderRegistry.all_classes()


def test_nvidia_default_models_contains_required_aliases() -> None:
    """All three required models must be in the default catalogue."""
    from hexstrike.providers.nvidia import NVIDIA_DEFAULT_MODELS

    aliases = set(NVIDIA_DEFAULT_MODELS.keys())
    assert "qwen3-coder-480b-a35b-instruct" in aliases
    # The requirement says "DeepSeek" + "Llama 3.3 70B" — we expose v3, r1, and 70b.
    assert any("deepseek" in a for a in aliases)
    assert any("llama-3.3-70b" in a for a in aliases)


def test_nvidia_resolves_alias_to_upstream_id() -> None:
    from hexstrike.providers.nvidia import NVIDIAProvider

    p = NVIDIAProvider(api_key="test-key")
    assert (
        p.resolve_model_id("qwen3-coder-480b-a35b-instruct")
        == "qwen/qwen3-coder-480b-a35b-instruct"
    )
    assert p.resolve_model_id("deepseek-v3") == "deepseek-ai/deepseek-v3"
    assert p.resolve_model_id("llama-3.3-70b-instruct") == "meta/llama-3.3-70b-instruct"


def test_nvidia_passes_through_unknown_alias() -> None:
    from hexstrike.providers.nvidia import NVIDIAProvider

    p = NVIDIAProvider(api_key="test-key")
    assert p.resolve_model_id("some/future-model") == "some/future-model"


def test_nvidia_add_model_at_runtime() -> None:
    from hexstrike.providers.nvidia import NVIDIAProvider

    p = NVIDIAProvider(api_key="test-key")
    p.add_model("my-qwen", "qwen/qwen3-coder-480b-a35b-instruct")
    assert p.resolve_model_id("my-qwen") == "qwen/qwen3-coder-480b-a35b-instruct"


def test_nvidia_reads_env(monkeypatch: pytest.MonkeyPatch) -> None:
    from hexstrike.providers.nvidia import NVIDIAProvider

    monkeypatch.setenv("NVIDIA_API_KEY", "env-key")
    monkeypatch.setenv("NVIDIA_BASE_URL", "https://example.test/v1")
    p = NVIDIAProvider()
    assert p.api_key == "env-key"
    assert p.base_url == "https://example.test/v1"


def test_nvidia_models_returns_aliases() -> None:
    from hexstrike.providers.nvidia import NVIDIAProvider

    p = NVIDIAProvider(api_key="k")
    models = p.models()
    assert "qwen3-coder-480b-a35b-instruct" in models
    assert "llama-3.3-70b-instruct" in models
    assert "deepseek-v3" in models
    assert "deepseek-r1" in models
