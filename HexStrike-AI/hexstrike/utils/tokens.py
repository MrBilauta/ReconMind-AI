"""Approximate token counting utilities (no external tokenizer required)."""

from __future__ import annotations


def estimate_tokens(text: str) -> int:
    """Very rough token estimate (~4 chars per token for English)."""
    if not text:
        return 0
    return max(1, len(text) // 4)
