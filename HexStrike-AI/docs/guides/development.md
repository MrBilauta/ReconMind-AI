# Development Guide

## Setup

```bash
make setup        # creates .venv, installs package + dev extras
source .venv/bin/activate
make test
make lint
make type-check
```

## Project layout

- `hexstrike/` — main package
  - `core/` — engine, config, runtime, logging, exceptions
  - `agents/` — base + concrete agents + orchestrator
  - `tools/` — tool base, registry, built-in tools
  - `mcp_servers/` — MCP server base, registry, examples
  - `api/` — FastAPI app and route modules
  - `utils/` — small helpers
  - `prompts/` — prompt template loader
- `prompts/` — versioned prompt templates & chains
- `tests/` — unit, integration, e2e
- `configs/` — environment-specific overrides
- `docker/` — Dockerfile and compose stack

## Adding a new agent

1. Subclass `hexstrike.agents.base.Agent`.
2. Decorate with `@AgentRegistry.register("your_name")`.
3. Implement `async def run(self, input, context) -> AgentResult`.

## Adding a new tool

1. Subclass `hexstrike.tools.base.Tool`.
2. Decorate with `@ToolRegistry.register`.
3. Implement `async def execute(self, params, context) -> ToolResult`.

## Adding a new MCP server

1. Subclass `hexstrike.mcp_servers.base.MCPServer`.
2. Decorate with `@MCPRegistry.register_class("your_name")`.
3. Implement `connect`, `disconnect`, `list_tools`, `call_tool`, `list_resources`.
