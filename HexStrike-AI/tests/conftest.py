"""Shared pytest fixtures."""

from __future__ import annotations

import pytest

from hexstrike.core.config import Settings


@pytest.fixture
def settings() -> Settings:
    """Default settings with a test environment override."""
    return Settings(environment="test", debug=True, log_level="WARNING")
