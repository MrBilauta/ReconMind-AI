"""A research-oriented agent: gathers, summarizes, and cites information."""

from __future__ import annotations

import time

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry


@AgentRegistry.register("research")
class ResearchAgent(Agent):
    """Agent specialized in multi-step research tasks."""

    name = "research"
    description = "Plans, searches, reads, and synthesizes information."

    async def run(self, agent_input: AgentInput, context: AgentContext) -> AgentResult:
        start = time.perf_counter()
        steps: list[dict] = []

        steps.append({"action": "plan", "goal": agent_input.goal})

        # Placeholder: real implementation would call LLM + tools
        output = AgentOutput(
            success=True,
            result=f"Research summary for goal: {agent_input.goal!r}",
            steps=steps,
            artifacts={},
        )
        duration_ms = (time.perf_counter() - start) * 1000
        return AgentResult(output=output, duration_ms=duration_ms)
