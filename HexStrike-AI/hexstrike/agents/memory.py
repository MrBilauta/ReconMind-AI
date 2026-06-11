"""Shared memory system for HexStrike agents to pass state during workflows."""

from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)


class SharedMemory:
    """In-memory key-value store shared across agents in a single workflow execution."""

    def __init__(self, initial_context: dict[str, Any] | None = None) -> None:
        self._store: dict[str, Any] = dict(initial_context) if initial_context else {}
        self._findings: list[dict[str, Any]] = []
        self._logs: list[str] = []

    def set(self, key: str, value: Any) -> None:
        """Store a variable in shared memory."""
        self._store[key] = value
        logger.debug("SharedMemory set: %s -> %s", key, value)

    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve a variable from shared memory."""
        return self._store.get(key, default)

    def get_all(self) -> dict[str, Any]:
        """Return the entire shared key-value store."""
        return dict(self._store)

    def add_finding(self, title: str, description: str, severity: str, mitigation: str | None = None) -> None:
        """Record a discovered security finding."""
        finding = {
            "title": title,
            "description": description,
            "severity": severity.upper(),
            "mitigation": mitigation,
        }
        self._findings.append(finding)
        logger.info("SharedMemory recorded finding: %s (%s)", title, severity)

    def get_findings(self) -> list[dict[str, Any]]:
        """Retrieve all recorded findings."""
        return list(self._findings)

    def add_log(self, message: str) -> None:
        """Add an execution log trace message."""
        self._logs.append(message)

    def get_logs(self) -> list[str]:
        """Retrieve all tracing logs."""
        return list(self._logs)

    def clear(self) -> None:
        """Reset all stores."""
        self._store.clear()
        self._findings.clear()
        self._logs.clear()
