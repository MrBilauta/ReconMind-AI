"""Registry for discovering and instantiating agents."""

from __future__ import annotations

import logging
from typing import Type

from hexstrike.agents.base import Agent

logger = logging.getLogger(__name__)


class AgentRegistry:
    """In-memory registry mapping agent names to their classes."""

    _agents: dict[str, Type[Agent]] = {}

    @classmethod
    def register(cls, name: str | None = None) -> callable:
        """Class decorator to register an agent."""

        def wrap(agent_cls: Type[Agent]) -> Type[Agent]:
            key = name or agent_cls.name or agent_cls.__name__.lower()
            cls._agents[key] = agent_cls
            logger.debug("Registered agent: %s -> %s", key, agent_cls.__name__)
            return agent_cls

        return wrap

    @classmethod
    def get(cls, name: str) -> Type[Agent]:
        if name not in cls._agents:
            raise KeyError(f"Agent not registered: {name!r}. Available: {list(cls._agents)}")
        return cls._agents[name]

    @classmethod
    def all(cls) -> dict[str, Type[Agent]]:
        return dict(cls._agents)
