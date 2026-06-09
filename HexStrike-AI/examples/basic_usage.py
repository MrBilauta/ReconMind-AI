"""Basic usage example: invoke an agent and a tool programmatically."""

from __future__ import annotations

import asyncio

from hexstrike.agents.base import AgentContext, AgentInput
from hexstrike.agents.research_agent import ResearchAgent
from hexstrike.tools.calculator_tool import CalculatorTool
from hexstrike.tools.base import ToolContext


async def main() -> None:
    # 1. Invoke an agent
    agent = ResearchAgent()
    result = await agent.run(
        AgentInput(goal="Explain Model Context Protocol in two sentences"),
        AgentContext(agent_id="research", session_id="demo"),
    )
    print("Agent output:", result.output.result)
    print(f"Duration: {result.duration_ms:.2f} ms")

    # 2. Invoke a tool
    tool = CalculatorTool()
    tool_result = await tool.execute({"expression": "(2 + 3) ** 2"}, ToolContext())
    print("Tool output:", tool_result.output)


if __name__ == "__main__":
    asyncio.run(main())
