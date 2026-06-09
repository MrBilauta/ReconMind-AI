"""Tests for the settings module."""

from __future__ import annotations

from hexstrike.core.config import Settings


def test_default_environment_is_development() -> None:
    s = Settings()
    assert s.environment == "development"
    assert s.is_development is True
    assert s.is_production is False


def test_is_production_flag() -> None:
    s = Settings(environment="production")
    assert s.is_production is True
