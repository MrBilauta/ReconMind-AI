"""Runtime that manages lifecycle of agents, tools, and MCP connections."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from hexstrike.core.config import Settings

logger = logging.getLogger(__name__)


class Runtime:
    """Async runtime that tracks background tasks and shared resources."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._tasks: set[asyncio.Task] = set()
        self._resources: dict[str, object] = {}
        self._shutdown_event = asyncio.Event()

    async def start(self) -> None:
        """Initialize runtime subsystems."""
        self._shutdown_event.clear()
        logger.debug("Runtime started")

    async def stop(self) -> None:
        """Cancel background tasks and release resources."""
        self._shutdown_event.set()
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks.clear()
        self._resources.clear()
        logger.debug("Runtime stopped")

    def register_task(self, coro) -> asyncio.Task:
        """Schedule a background task tracked by the runtime."""
        task = asyncio.create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    def register_resource(self, name: str, resource: object) -> None:
        """Register a shared resource for lifecycle management."""
        self._resources[name] = resource

    def get_resource(self, name: str) -> object | None:
        return self._resources.get(name)

    @property
    def is_shutting_down(self) -> bool:
        return self._shutdown_event.is_set()

    @asynccontextmanager
    async def lifespan(self) -> AsyncIterator[None]:
        """Context manager helper for FastAPI-style lifespans."""
        await self.start()
        try:
            yield
        finally:
            await self.stop()
