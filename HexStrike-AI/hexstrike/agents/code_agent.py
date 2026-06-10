"""A coding-oriented agent: writes, reviews, and tests code.

Uses the default provider (typically NVIDIA NIM) when a real API key is
configured; falls back to a deterministic stub otherwise.
"""

from __future__ import annotations

import time

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry
from hexstrike.providers.base import ChatRequest, Message, ProviderAuthError
from hexstrike.providers.router import ModelRouter


@AgentRegistry.register("code")
class CodeAgent(Agent):
    """Agent specialized in code generation and refactoring."""

    name = "code"
    description = "Generates, edits, and reviews code with safe tool usage."
    #: Default upstream alias — points at Qwen3 Coder in configs/app.yaml.
    default_model: str = "code-agent"

    def __init__(self, **kwargs) -> None:
        super().__init__(**kwargs)
        self.router: ModelRouter | None = self.config.get("router")

    async def run(self, agent_input: AgentInput, context: AgentContext) -> AgentResult:
        start = time.perf_counter()
        steps: list[dict] = [{"action": "analyze", "goal": agent_input.goal}]

        text: str | None = None
        if self.router is not None:
            try:
                req = ChatRequest(
                    model=self.default_model,
                    messages=[
                        Message(
                            role="system",
                            content=(
                                "You are an expert software engineer. "
                                "Produce clean, runnable code with brief explanations."
                            ),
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
            text = f"Code solution for goal: {agent_input.goal!r}"

        output = AgentOutput(success=True, result=text, steps=steps)
        duration_ms = (time.perf_counter() - start) * 1000
        return AgentResult(output=output, duration_ms=duration_ms)
