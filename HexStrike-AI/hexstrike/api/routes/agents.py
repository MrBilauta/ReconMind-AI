"""Agent invocation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from hexstrike.agents.base import AgentInput
from hexstrike.agents.registry import AgentRegistry

router = APIRouter()


@router.get("/")
async def list_agents() -> dict:
    """List all registered agents."""
    return {"agents": list(AgentRegistry.all().keys())}


@router.post("/{name}/invoke")
async def invoke_agent(name: str, payload: AgentInput) -> dict:
    """Invoke a registered agent by name."""
    try:
        agent_cls = AgentRegistry.get(name)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    agent = agent_cls()
    from hexstrike.agents.base import AgentContext

    ctx = AgentContext(agent_id=name, session_id=payload.context.get("session_id", "default"))
    result = await agent.run(payload, ctx)
    return result.output.model_dump()
