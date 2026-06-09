"""Main engine: wires together agents, tools, MCP servers, and the runtime."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from hexstrike.core.config import Settings, get_settings
from hexstrike.core.runtime import Runtime

logger = logging.getLogger(__name__)


class Engine:
    """Top-level orchestrator for HexStrike AI.

    The engine is the single entry point for starting the framework, registering
    agents and tools, and dispatching work via the runtime.
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.runtime = Runtime(settings=self.settings)
        self._started = False
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        """Start the engine and its subsystems."""
        async with self._lock:
            if self._started:
                return
            logger.info("Starting HexStrike engine (env=%s)", self.settings.environment)
            await self.runtime.start()
            self._started = True

    async def stop(self) -> None:
        """Gracefully shut down the engine."""
        async with self._lock:
            if not self._started:
                return
            logger.info("Stopping HexStrike engine")
            await self.runtime.stop()
            self._started = False

    async def __aenter__(self) -> "Engine":
        await self.start()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        await self.stop()
