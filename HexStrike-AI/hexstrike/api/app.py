"""FastAPI application factory for HexStrike AI."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from hexstrike.api.routes import agents, health, mcp, tools
from hexstrike.core.config import get_settings
from hexstrike.core.engine import Engine
from hexstrike.core.logging import configure_logging


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(level=settings.log_level, json_output=settings.is_production)
    engine = Engine(settings=settings)
    await engine.start()
    app.state.engine = engine
    try:
        yield
    finally:
        await engine.stop()


def create_app() -> FastAPI:
    """Application factory."""
    settings = get_settings()
    app = FastAPI(
        title="HexStrike AI",
        version="0.1.0",
        description="Production-grade AI agent framework with MCP integration",
        lifespan=_lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, tags=["health"])
    app.include_router(agents.router, prefix=f"{settings.api_prefix}/agents", tags=["agents"])
    app.include_router(tools.router, prefix=f"{settings.api_prefix}/tools", tags=["tools"])
    app.include_router(mcp.router, prefix=f"{settings.api_prefix}/mcp", tags=["mcp"])

    return app
