"""Tests for agent and tool registries (the core registration mechanism)."""

from __future__ import annotations

import pytest

from hexstrike.agents.registry import AgentRegistry
from hexstrike.tools.registry import ToolRegistry


def test_builtin_agents_are_registered() -> None:
    """Importing the agents package must register built-in agents."""
    # The hexstrike package init imports the subpackages, so this works.
    from hexstrike import agents  # noqa: F401

    registered = set(AgentRegistry.all().keys())
    assert {"research", "code"}.issubset(registered), registered


def test_builtin_tools_are_registered() -> None:
    """Importing the tools package must register built-in tools."""
    from hexstrike import tools  # noqa: F401

    registered = set(ToolRegistry.all().keys())
    assert {"calculator", "http", "search"}.issubset(registered), registered


def test_agent_registry_instantiate_returns_instance() -> None:
    from hexstrike import agents  # noqa: F401
    from hexstrike.agents.research_agent import ResearchAgent

    instance = AgentRegistry.instantiate("research")
    assert isinstance(instance, ResearchAgent)


def test_agent_registry_get_unknown_raises() -> None:
    with pytest.raises(KeyError):
        AgentRegistry.get("does-not-exist")


def test_tool_registry_invoke_calculator() -> None:
    import asyncio

    from hexstrike import tools  # noqa: F401
    from hexstrike.tools.base import ToolContext

    result = asyncio.run(
        ToolRegistry.invoke(
            "calculator", {"expression": "(2 + 3) * 4"}, context=ToolContext()
        )
    )
    assert result.success
    assert result.output["value"] == 20


def test_tool_registry_get_unknown_raises() -> None:
    with pytest.raises(KeyError):
        ToolRegistry.get("does-not-exist")
