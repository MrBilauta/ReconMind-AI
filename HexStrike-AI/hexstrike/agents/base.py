"""Abstract base class for all HexStrike agents."""

from __future__ import annotations

import abc
import time
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from hexstrike.agents.memory import SharedMemory


class AgentInput(BaseModel):
    """Structured input for an agent invocation."""

    goal: str = Field(..., description="High-level goal to achieve")
    context: dict[str, Any] = Field(default_factory=dict)
    tools_allowed: list[str] | None = Field(default=None)
    max_steps: int = Field(default=10, ge=1, le=100)


class AgentOutput(BaseModel):
    """Structured output from an agent invocation."""

    success: bool
    result: Any = None
    steps: list[dict[str, Any]] = Field(default_factory=list)
    artifacts: dict[str, str] = Field(default_factory=dict)
    error: str | None = None


@dataclass
class AgentContext:
    """Runtime context shared with an agent during execution."""

    agent_id: str
    session_id: str
    project_id: str | None = None
    workspace_id: str | None = None
    agent_run_id: str | None = None
    db: Session | None = None
    memory: SharedMemory = field(default_factory=SharedMemory)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResult:
    """Result of an agent execution, including the final output and metadata."""

    output: AgentOutput
    duration_ms: float
    tokens_used: int = 0


class Agent(abc.ABC):
    """Abstract base class for all agents."""

    name: str = "base"
    description: str = ""

    def __init__(self, **kwargs: Any) -> None:
        self.config: dict[str, Any] = kwargs

    @abc.abstractmethod
    async def run(self, agent_input: AgentInput, context: AgentContext) -> AgentResult:
        """Execute the agent and return a result."""

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} name={self.name!r}>"
