"""HexStrike AI - Production-grade agent framework with MCP integration.

Importing this package triggers registration of built-in agents, tools,
MCP server classes, and LLM providers. If you only want the public API,
import the explicit submodules (``hexstrike.agents``, ``hexstrike.tools``,
``hexstrike.providers`` …) directly.
"""

from __future__ import annotations

# Order matters: core first, then registries, then concrete implementations
# so that @register decorators see fully-initialised base classes.
from hexstrike.core import Engine, Runtime, Settings, get_settings  # noqa: F401

# Trigger agent / tool / MCP-server / provider registration by importing
# the subpackages.
from hexstrike import agents  # noqa: F401
from hexstrike import tools  # noqa: F401
from hexstrike import mcp_servers  # noqa: F401
from hexstrike import providers  # noqa: F401

__version__ = "0.1.0"
__author__ = "HexStrike AI Team"
__license__ = "MIT"

__all__ = [
    "Engine",
    "Runtime",
    "Settings",
    "get_settings",
    "__version__",
]
