"""FastAPI application factory for HexStrike AI."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from hexstrike.api.routes import (
    agents,
    ai_security,
    approvals,
    audit,
    evidence,
    findings,
    health,
    intake,
    mcp,
    platform,
    providers,
    security_audit,
    tools,
)
from hexstrike.core.config import get_settings
from hexstrike.core.engine import Engine
from hexstrike.core.logging import configure_logging
from hexstrike.providers.config import load_config
from hexstrike.providers.router import ModelRouter


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(level=settings.log_level, json_output=settings.is_production)

    # Import the package so built-in provider decorators execute even when
    # callers import registry modules directly.
    from hexstrike import providers as _providers  # noqa: F401

    # Initialise the model router from configs/app.yaml. This populates the
    # global ProviderRegistry with live provider *instances* so the
    # providers HTTP routes can see them.
    router: ModelRouter = load_config(settings.providers_config_path)
    app.state.router = router

    from hexstrike.core.database import init_db
    init_db()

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
        version="0.2.0",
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
    app.include_router(providers.router, prefix=f"{settings.api_prefix}/providers", tags=["providers"])
    app.include_router(
        security_audit.router,
        prefix=f"{settings.api_prefix}/security-audit",
        tags=["security-audit"],
    )
    app.include_router(
        ai_security.router,
        prefix=f"{settings.api_prefix}",
        tags=["ai-security"],
    )
    app.include_router(
        platform.router,
        prefix=f"{settings.api_prefix}",
        tags=["platform"],
    )

    # Phase 2 — Research Assistant platform routes
    app.include_router(
        intake.router,
        prefix=f"{settings.api_prefix}",
        tags=["intake"],
    )
    app.include_router(
        findings.router,
        prefix=f"{settings.api_prefix}",
        tags=["findings"],
    )
    app.include_router(
        evidence.router,
        prefix=f"{settings.api_prefix}",
        tags=["evidence"],
    )
    app.include_router(
        approvals.router,
        prefix=f"{settings.api_prefix}",
        tags=["approvals"],
    )
    app.include_router(
        audit.router,
        prefix=f"{settings.api_prefix}",
        tags=["audit"],
    )

    from fastapi.middleware.wsgi import WSGIMiddleware
    from hexstrike.hexstrike_server import app as flask_app
    app.mount("/flask", WSGIMiddleware(flask_app))

    return app

