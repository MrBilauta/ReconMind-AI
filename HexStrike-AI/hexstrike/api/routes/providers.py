"""Provider & model-routing endpoints."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from hexstrike.providers.base import (
    ChatRequest,
    Message,
    ProviderError,
)
from hexstrike.providers.config import load_config
from hexstrike.providers.registry import ProviderRegistry
from hexstrike.providers.router import ModelRouter

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_router(request: Request | None = None) -> ModelRouter:
    """Return the configured router.

    Prefers the router stored in ``app.state`` by the lifespan (production
    path). Falls back to loading the config on the fly for callers that
    didn't go through the lifespan (TestClient, scripts, etc.).
    """
    if request is not None:
        state_router = getattr(request.app.state, "router", None)
        if state_router is not None:
            return state_router
    # Fallback: try the autoloaded one; otherwise re-read the file.
    try:
        return load_config()
    except FileNotFoundError:
        # No config — return a router over whatever happens to be in the
        # registries at this point.
        return ModelRouter(default_provider="nvidia")


class ChatBody(BaseModel):
    """Request body for ``POST /providers/chat``."""

    model: str = Field(..., description="Logical model name or 'provider:model'")
    messages: list[Message]
    temperature: float = 0.7
    top_p: float = 1.0
    max_tokens: int | None = None


@router.get("/")
async def list_providers(request: Request) -> dict:
    """List registered provider classes and live instances."""
    return {
        "classes": sorted(ProviderRegistry.all_classes().keys()),
        "instances": sorted(ProviderRegistry.all().keys()),
    }


@router.get("/models")
async def list_models(request: Request) -> dict:
    """List every model known to any instantiated provider, plus the router table."""
    out: dict[str, list[str]] = {}
    for name, prov in ProviderRegistry.all().items():
        out[name] = prov.models()
    return {
        "by_provider": out,
        "routes": {
            alias: {"provider": entry.provider_name, "upstream_id": entry.upstream_id}
            for alias, entry in _get_router(request).all_routes().items()
        },
    }


@router.post("/chat")
async def chat(body: ChatBody, request: Request) -> dict:
    """Route a chat request to the appropriate provider."""
    try:
        request_obj = ChatRequest(
            model=body.model,
            messages=body.messages,
            temperature=body.temperature,
            top_p=body.top_p,
            max_tokens=body.max_tokens,
        )
        response = await _get_router(request).chat(request_obj)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ProviderError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "model": response.model,
        "content": response.content,
        "finish_reason": response.finish_reason,
        "usage": {
            "prompt_tokens": response.usage.prompt_tokens,
            "completion_tokens": response.usage.completion_tokens,
            "total_tokens": response.usage.total_tokens,
        },
    }
