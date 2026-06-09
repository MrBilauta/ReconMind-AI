"""Text utilities used across the codebase."""

from __future__ import annotations

import re

_NON_SLUG = re.compile(r"[^a-z0-9]+")


def truncate(text: str, max_chars: int = 2000, suffix: str = "...") -> str:
    """Truncate text to at most `max_chars` characters, appending a suffix."""
    if len(text) <= max_chars:
        return text
    return text[: max(0, max_chars - len(suffix))] + suffix


def slugify(text: str) -> str:
    """Lowercase, strip non-alphanumerics, and join with hyphens."""
    slug = _NON_SLUG.sub("-", text.lower()).strip("-")
    return slug or "untitled"
