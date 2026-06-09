"""Orchestrator that coordinates multiple agents on a shared goal."""

from __future__ import annotations

import asyncio

import structlog

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry

logger = structlog.get_logger(__name__)


class Orchestrator:
    """Runs a sequence of agents and aggregates their results."""

    def __init__(self, agents: list[Agent] | None = None) -> None:
        self.agents: list[Agent] = agents or []

    def add(self, agent: Agent) -> "Orchestrator":
        self.agents.append(agent)
        return self

    async def run(self, agent_input: AgentInput, context: AgentContext) -> list[AgentResult]:
        """Run all agents sequentially, threading outputs forward."""
        results: list[AgentResult] = []
        shared_context: dict = dict(agent_input.context)

        for agent in self.agents:
            logger.info("orchestrator.step", agent=agent.name)
            inp = agent_input.model_copy(update={"context": shared_context})
            result = await agent.run(inp, context)
            results.append(result)
            if result.output.success:
                shared_context[f"{agent.name}_result"] = result.output.result
            else:
                logger.warning("orchestrator.step_failed", agent=agent.name)
                break
        return results

    async def run_parallel(self, agent_input: AgentInput, context: AgentContext) -> list[AgentResult]:
        """Run all agents in parallel and return their results."""
        return await asyncio.gather(
            *(agent.run(agent_input, context) for agent in self.agents)
        )
