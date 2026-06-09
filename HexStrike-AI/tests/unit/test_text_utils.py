"""Tests for text utilities."""

from __future__ import annotations

from hexstrike.utils.text import slugify, truncate


def test_truncate_short_text_unchanged() -> None:
    assert truncate("hi", max_chars=10) == "hi"


def test_truncate_appends_suffix() -> None:
    assert truncate("abcdefghij", max_chars=5) == "ab..."


def test_slugify_basic() -> None:
    assert slugify("Hello, World!") == "hello-world"


def test_slugify_strips_and_collapses() -> None:
    assert slugify("  ___foo___bar___  ") == "foo-bar"
