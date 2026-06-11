"""Registry for discovering and instantiating agents.

The registry supports two usage styles:

* Class decorator (factory style)::

      @AgentRegistry.register("research")
      class ResearchAgent(Agent): ...

* Direct instance registration::

      AgentRegistry.register_instance(ResearchAgent())

Either form must be executed (e.g. by importing the module that contains it)
before :meth:`AgentRegistry.get` is called.
"""

from __future__ import annotations

import logging
from typing import Union

from hexstrike.agents.base import Agent

logger = logging.getLogger(__name__)

AgentLike = Union[type[Agent], Agent]


class AgentRegistry:
    """In-memory registry mapping agent names to agent classes (or instances)."""

    _agents: dict[str, AgentLike] = {}

    @classmethod
    def register(cls, name: str | None = None) -> callable:
        """Class-decorator factory that registers an :class:`Agent` subclass.

        Use as ``@AgentRegistry.register("my_agent")`` or ``@AgentRegistry.register()``.
        """

        def wrap(agent_cls: type[Agent]) -> type[Agent]:
            key = name or agent_cls.name or agent_cls.__name__.lower()
            if not key or not isinstance(key, str):
                raise ValueError(f"Invalid agent name: {key!r}")
            cls._agents[key] = agent_cls
            logger.debug("Registered agent class: %s -> %s", key, agent_cls.__name__)
            return agent_cls

        return wrap

    @classmethod
    def register_instance(cls, agent: Agent, name: str | None = None) -> Agent:
        """Register an already-constructed agent instance."""
        key = name or agent.name or agent.__class__.__name__.lower()
        if not key or not isinstance(key, str):
            raise ValueError(f"Invalid agent name: {key!r}")
        cls._agents[key] = agent
        logger.debug("Registered agent instance: %s -> %s", key, agent.__class__.__name__)
        return agent

    @classmethod
    def get(cls, name: str) -> AgentLike:
        if name not in cls._agents:
            raise KeyError(
                f"Agent not registered: {name!r}. Available: {list(cls._agents)}"
            )
        return cls._agents[name]

    @classmethod
    def instantiate(cls, name: str) -> Agent:
        """Return a fresh instance for the given name.

        If the registered value is a class, instantiate it with no arguments.
        If it's already an instance, return a *copy* by calling the class with
        no args (i.e. same as a fresh instance).
        """
        entry = cls.get(name)
        if isinstance(entry, type):
            return entry()
        return entry.__class__()

    @classmethod
    def all(cls) -> dict[str, AgentLike]:
        return dict(cls._agents)

    @classmethod
    def discover(cls, package_name: str = "hexstrike.agents") -> None:
        """Dynamically discover and load all agent modules in a package."""
        import importlib
        import pkgutil

        try:
            package = importlib.import_module(package_name)
        except ImportError as e:
            logger.error("Failed to import agent package %s: %s", package_name, e)
            return

        if not hasattr(package, "__path__"):
            logger.warning("Package %s does not have __path__. Skipping discovery.", package_name)
            return

        for _, module_name, _ in pkgutil.iter_modules(package.__path__):
            full_name = f"{package_name}.{module_name}"
            try:
                importlib.import_module(full_name)
                logger.debug("Successfully discovered and loaded module: %s", full_name)
            except Exception as e:
                logger.error("Failed to load agent module %s: %s", full_name, e)

    @classmethod
    def clear(cls) -> None:
        """Reset the registry (test-only helper)."""
        cls._agents.clear()
