"""Load and render prompt templates from disk."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from hexstrike.core.exceptions import PromptError


class PromptLoader:
    """Simple Jinja-free template loader using ``str.format``."""

    def __init__(self, base_dir: str | Path) -> None:
        self.base_dir = Path(base_dir)

    def _read(self, name: str) -> str:
        candidates = [
            self.base_dir / f"{name}.md",
            self.base_dir / f"{name}.txt",
            self.base_dir / f"{name}.yaml",
        ]
        for path in candidates:
            if path.exists():
                return path.read_text(encoding="utf-8")
        raise PromptError(f"Prompt template not found: {name!r}")

    def render(self, name: str, **variables: Any) -> str:
        """Load a template and substitute variables."""
        template = self._read(name)
        try:
            return template.format(**variables)
        except KeyError as exc:
            raise PromptError(f"Missing variable for prompt {name!r}: {exc.args[0]}") from exc

    def metadata(self, name: str) -> dict:
        """Load YAML front-matter metadata if present."""
        raw = self._read(name)
        if not raw.startswith("---"):
            return {}
        try:
            _, fm, _ = raw.split("---", 2)
            return yaml.safe_load(fm) or {}
        except ValueError:
            return {}


def load_prompt(name: str, base_dir: str | Path = "prompts/templates", **variables: Any) -> str:
    """Convenience function to load and render a prompt by name."""
    return PromptLoader(base_dir).render(name, **variables)
