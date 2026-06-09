"""A coding-oriented agent: writes, reviews, and tests code."""

from __future__ import annotations

import time

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry


@AgentRegistry.register("code")
class CodeAgent(Agent):
    """Agent specialized in code generation and refactoring."""

    name = "code"
    description = "Generates, edits, and reviews code with safe tool usage."

    async def run(self, agent_input: AgentInput, context: AgentContext) -> AgentResult:
        start = time.perf_counter()
        steps: list[dict] = [{"action": "analyze", "goal": agent_input.goal}]
        output = AgentOutput(
            success=True,
            result=f"Code solution for goal: {agent_input.goal!r}",
            steps=steps,
        )
        duration_ms = (time.perf_counter() - start) * 1000
        return AgentResult(output=output, duration_ms=duration_ms)
