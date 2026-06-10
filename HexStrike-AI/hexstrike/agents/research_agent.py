"""A research-oriented agent: gathers, summarizes, and cites information.

Uses the default provider (typically NVIDIA NIM) when a real API key is
configured; falls back to a deterministic stub otherwise so unit tests and
local development work without a key.
"""

from __future__ import annotations

import time

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry
from hexstrike.providers.base import ChatRequest, Message, ProviderAuthError
from hexstrike.providers.router import ModelRouter


@AgentRegistry.register("research")
class ResearchAgent(Agent):
    """Agent specialized in multi-step research tasks."""

    name = "research"
    description = "Plans, searches, reads, and synthesizes information."
    #: Default upstream alias — configurable per-deployment.
    default_model: str = "research-agent"  # resolved via router

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.router: ModelRouter | None = self.config.get("router")

    async def run(self, agent_input: AgentInput, context: AgentContext) -> AgentResult:
        start = time.perf_counter()
        steps: list[dict] = []
        steps.append({"action": "plan", "goal": agent_input.goal})

        text: str | None = None
        # If a router was injected and the model can be resolved, use it.
        if self.router is not None:
            try:
                req = ChatRequest(
                    model=self.default_model,
                    messages=[
                        Message(
                            role="system",
                            content="You are a precise, thorough research assistant.",
                        ),
                        Message(role="user", content=agent_input.goal),
                    ],
                )
                resp = await self.router.chat(req)
                text = resp.content
                steps.append(
                    {
                        "action": "llm",
                        "model": resp.model,
                        "usage": {
                            "prompt": resp.usage.prompt_tokens,
                            "completion": resp.usage.completion_tokens,
                        },
                    }
                )
            except (KeyError, ProviderAuthError) as exc:
                steps.append({"action": "llm_fallback", "reason": str(exc)})

        if text is None:
            text = f"Research summary for goal: {agent_input.goal!r}"

        output = AgentOutput(success=True, result=text, steps=steps, artifacts={})
        duration_ms = (time.perf_counter() - start) * 1000
        return AgentResult(output=output, duration_ms=duration_ms)
