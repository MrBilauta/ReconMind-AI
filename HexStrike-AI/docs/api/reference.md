# API Reference

The HexStrike HTTP API is exposed under the configurable prefix `API_PREFIX` (default: `/api/v1`).

## Health

### `GET /health`
Returns the service status and version.

```json
{ "status": "ok", "version": "0.1.0" }
```

### `GET /ready`
Returns readiness probe result.

## Agents

### `GET /api/v1/agents/`
List all registered agent names.

### `POST /api/v1/agents/{name}/invoke`
Invoke a registered agent.

**Body** (`AgentInput`):
```json
{ "goal": "...", "context": { ... }, "max_steps": 10 }
```

## Tools

### `GET /api/v1/tools/`
List all registered tool names.

### `POST /api/v1/tools/{name}/invoke`
Invoke a tool with arbitrary JSON parameters.

## MCP

### `GET /api/v1/mcp/`
List all active MCP server connections.

### `GET /api/v1/mcp/{name}/tools`
List tools exposed by a server.

### `POST /api/v1/mcp/{name}/call/{tool}`
Invoke an MCP tool.
