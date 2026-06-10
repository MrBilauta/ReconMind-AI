"""Agent implementations and base classes.

Importing this package triggers registration of all built-in agents
(via the ``@AgentRegistry.register`` decorators on the concrete modules).
"""

from hexstrike.agents.base import Agent, AgentContext, AgentInput, AgentOutput, AgentResult
from hexstrike.agents.registry import AgentRegistry

# Importing concrete agent modules is what actually populates AgentRegistry.
# These imports are intentionally not in __all__: they have the side effect
# of registering the agents with the global registry.
from hexstrike.agents import research_agent  # noqa: F401
from hexstrike.agents import code_agent  # noqa: F401

__all__ = [
    "Agent",
    "AgentContext",
    "AgentInput",
    "AgentOutput",
    "AgentResult",
    "AgentRegistry",
]
