# HexStrike AI — Codebase Audit & Repair Report

**Date:** 2026-06-09
**Auditor scope:** full project, with focus on agent/tool/MCP registration, FastAPI startup, imports, and the pytest suite.

---

## 0. Provider auto-registration repair

### Root cause

Provider registration depended on two fragile assumptions:

1. `hexstrike.providers` had to be imported before any direct access to `ProviderRegistry`.
2. `configs/app.yaml` had to be loaded from the repo root CWD.

That meant direct imports like `from hexstrike.providers.registry import ProviderRegistry` could see an empty registry, and startup could miss provider instances when the process was launched from the workspace root instead of the repo folder.

### Fix

The provider layer now bootstraps itself deterministically:

1. `hexstrike.providers.registry` imports the built-in NVIDIA module on import, so the decorator runs even when callers import the registry directly.
2. `ProviderRegistry.register_instance()` now records the class as well as the instance.
3. Provider config paths resolve against the project root instead of the current working directory.
4. FastAPI startup explicitly imports `hexstrike.providers` before calling `load_config()`.

### Verification

All provider-focused tests now pass, and the full suite is green:

```text
tests/unit/test_nvidia_provider.py
tests/unit/test_provider_config.py
tests/integration/test_api_providers.py
```

```text
56 passed, 1 warning
```

Live checks after startup:

```text
from hexstrike.providers.registry import ProviderRegistry
print(ProviderRegistry.all())
```

```text
{'nvidia': <NVIDIAProvider name='nvidia' base_url='https://integrate.api.nvidia.com/v1'>}
```

```text
curl http://127.0.0.1:8000/api/v1/providers/models
```

```json
{"by_provider":{"nvidia":["qwen3-coder-480b-a35b-instruct","deepseek-v3","deepseek-r1","llama-3.3-70b-instruct"]},"routes":{"qwen3-coder-480b-a35b-instruct":{"provider":"nvidia","upstream_id":"qwen3-coder-480b-a35b-instruct"},"deepseek-v3":{"provider":"nvidia","upstream_id":"deepseek-v3"},"deepseek-r1":{"provider":"nvidia","upstream_id":"deepseek-r1"},"llama-3.3-70b-instruct":{"provider":"nvidia","upstream_id":"llama-3.3-70b-instruct"},"code-agent":{"provider":"nvidia","upstream_id":"qwen3-coder-480b-a35b-instruct"},"research-agent":{"provider":"nvidia","upstream_id":"deepseek-v3"},"default-llm":{"provider":"nvidia","upstream_id":"llama-3.3-70b-instruct"}}}
```

---

## 1. Summary

| Item | Before | After |
|---|---|---|
| `pytest` | **1 failed** (e2e) | **30 passed** (0 failed) |
| `AgentRegistry` populated at startup | **0 agents** | **2 agents** (`research`, `code`) |
| `ToolRegistry` populated at startup | **0 tools** | **3 tools** (`calculator`, `http`, `search`) |
| `MCPRegistry` classes registered | **0** | **2** (`filesystem`, `git`) |
| FastAPI app boots under uvicorn | ✗ (404 on invoke) | ✓ (200 on `/health` and all routes) |
| Broken imports / circulars | several | none |
| Type-hint issues | 1 (`MCPServerInfo`) | 0 |

The single reported pytest failure (`Agent not registered: 'research'. Available: []`) was the visible symptom of a class of issues described below; fixing the root cause resolved every related failure.

---

## 2. Issues found, root causes, and fixes

### Issue 1 — Registries were empty at runtime  *(root cause of the reported failure)*

**Symptom**
```
AssertionError: {"detail":"Agent not registered: 'research'. Available: []"}
```

**Root cause**
`@AgentRegistry.register("research")` (and the analogous decorators on tools and MCP server classes) only run *when the module defining the class is imported*. The sub-package `__init__.py` files were:

```python
# hexstrike/agents/__init__.py
from hexstrike.agents.base import Agent, AgentContext, AgentResult
__all__ = ["Agent", "AgentContext", "AgentResult"]
```

…which never imported `research_agent.py` or `code_agent.py`, so the decorators never executed and the registries stayed empty `{}`. The same pattern existed in `tools/` and `mcp_servers/`.

**Fix**
Made each sub-package `__init__.py` import its concrete modules so registration happens as a side-effect of `import hexstrike.agents` (and likewise for tools and MCP). The top-level `hexstrike/__init__.py` now also imports the sub-packages, so simply importing the project (or any of its API routes, or the FastAPI app factory) automatically populates all three registries.

Files changed:

- `hexstrike/__init__.py` — now imports `hexstrike.core` and the three sub-packages.
- `hexstrike/agents/__init__.py` — imports `research_agent` and `code_agent`.
- `hexstrike/tools/__init__.py` — imports `calculator_tool`, `http_tool`, `search_tool`.
- `hexstrike/mcp_servers/__init__.py` — imports `filesystem_server` and `git_server`.

### Issue 2 — `ToolRegistry.register` could not handle the decorator usage

**Symptom (latent)** — `register` was a `classmethod` that *expected* an already-constructed `Tool` instance, but the concrete tools were using it as a class decorator:

```python
@ToolRegistry.register          # passes the class, not an instance
class CalculatorTool(Tool): ...
```

When invoked via the API this would have stored the *class object* under the name and the concurrency-slot caller (`await tool(params, ctx)`) would have raised `TypeError: 'type' object is not callable` the first time the tool was used.

**Root cause** — confused dual-purpose API: `register` was being asked to act as both an instance-accepting classmethod *and* a class-decorator factory.

**Fix**
Refactored `ToolRegistry` (and `AgentRegistry` for symmetry) so that:

- `register(name=None)` is a **decorator factory** that accepts a *class* and stores it.
- `register_instance(instance, name=None)` accepts a *constructed instance*.
- A new `instantiate(name)` method returns a fresh instance for either form.
- `invoke(...)` uses `instantiate` to obtain a real object before calling it.
- Added a `clear()` helper for tests.

Same change made to `MCPRegistry` (renamed `register_class`, added `get_class`, `all_classes`, `clear`).

Files changed:

- `hexstrike/agents/registry.py`
- `hexstrike/tools/registry.py`
- `hexstrike/mcp_servers/registry.py`

### Issue 3 — Tool decorator calls missing parens / name

**Root cause** — the concrete tools used `@ToolRegistry.register` with no parens and no name, so the (broken) `register` method received the *class* and the registry was empty.

**Fix** — Updated each tool to use the proper decorator form:

```python
@ToolRegistry.register("calculator")
class CalculatorTool(Tool): ...
```

Also tightened `execute()` signatures to be robust (`str(params.get(...))`, defaulting `headers` to `{}` via `or {}`).

Files changed:

- `hexstrike/tools/calculator_tool.py`
- `hexstrike/tools/http_tool.py`
- `hexstrike/tools/search_tool.py`

### Issue 4 — `MCPServerInfo` used a mutable default via `# type: ignore`

**Root cause** —

```python
@dataclass
class MCPServerInfo:
    capabilities: list[str] = None  # type: ignore[assignment]
```

…with `__post_init__` rescuing the value. The annotation is unsound (mutable defaults should use `field(default_factory=...)`) and the `type: ignore` only papers over the type checker — `mypy --strict` would still reject it.

**Fix**

```python
from dataclasses import dataclass, field

@dataclass
class MCPServerInfo:
    capabilities: list[str] = field(default_factory=list)
```

Also made `MCPServer.info()` defensive by casting the config values to `str`.

Files changed:

- `hexstrike/mcp_servers/base.py`

### Issue 5 — `routes/agents.py` instantiated the agent via the *class* stored in the registry

After Issue 1 was fixed, the registry correctly held the agent *class*, but the route was doing:

```python
agent_cls = AgentRegistry.get(name)
agent = agent_cls()        # only works if get() returns a class
```

If at some point we store an instance (e.g. via `register_instance`), this code path would break.

**Fix** — use the new `AgentRegistry.instantiate(name)` helper that handles both class and instance entries safely. Same change for tools.

Files changed:

- `hexstrike/api/routes/agents.py`
- `hexstrike/api/routes/tools.py`
- `hexstrike/api/routes/mcp.py` — also added `connect` / `disconnect` endpoints (the previous file was missing them) and made the class lookup go through `get_class`.

### Issue 6 — `routes/mcp.py` previously had no `connect` endpoint and listed no class names

**Root cause** — the file only exposed `list_servers`, `list_server_tools`, `call_server_tool`. There was no way to bring an MCP server online via HTTP. `list_servers` also never reported *which classes* were available.

**Fix** — added:

- `POST /api/v1/mcp/{name}/connect` — instantiates a registered MCP class, connects it, and adds it to the instance registry.
- `POST /api/v1/mcp/{name}/disconnect`
- `GET /api/v1/mcp/` now returns both `classes` and `servers`.

### Issue 7 — `routes/agents.py` used a local import (`from hexstrike.agents.base import AgentContext`)

**Root cause** — the local import was a smell that suggested the author wasn't sure whether top-level imports would work. There was no circular import, but the import order in `hexstrike/__init__.py` was wrong (see Issue 1).

**Fix** — moved `AgentContext` and `AgentInput` to the module-level imports; verified no circular import remains.

### Issue 8 — No integration test coverage for the newly-registered components

**Fix** — added three new test modules that lock in the registration behaviour and exercise the full HTTP stack:

- `tests/unit/test_registries.py` — verifies built-in agents/tools register on import; verifies `instantiate` returns correct class types; verifies `get` raises on unknown names.
- `tests/unit/test_mcp_registry.py` — verifies MCP class registration, lifecycle (connect/list/call/disconnect) of `FilesystemMCPServer`, and that the sandbox refuses `..`-style escapes.
- `tests/integration/test_api_tools.py` — `GET /api/v1/tools/`, `POST /api/v1/tools/calculator/invoke`, 404 path.
- `tests/integration/test_api_agents.py` — list agents, invoke `research` and `code`, 404 path.
- `tests/integration/test_api_mcp.py` — list classes/servers, full connect→list→call→disconnect cycle.

Test count grew from **10 → 30**, all passing.

---

## 3. Files modified

| File | Change |
|---|---|
| `hexstrike/__init__.py` | Added sub-package imports so registration runs at startup |
| `hexstrike/agents/__init__.py` | Imports `research_agent` and `code_agent` to trigger decorators |
| `hexstrike/agents/registry.py` | Decorator factory + `register_instance` + `instantiate` + `clear` |
| `hexstrike/tools/__init__.py` | Imports all concrete tool modules |
| `hexstrike/tools/registry.py` | Same redesign as agent registry |
| `hexstrike/tools/calculator_tool.py` | `@ToolRegistry.register("calculator")`; robust `str()` coercion |
| `hexstrike/tools/http_tool.py` | `@ToolRegistry.register("http")`; safe defaults |
| `hexstrike/tools/search_tool.py` | `@ToolRegistry.register("search")` |
| `hexstrike/mcp_servers/__init__.py` | Imports concrete MCP server modules |
| `hexstrike/mcp_servers/base.py` | `field(default_factory=list)` for capabilities; defensive `str()` in `info()` |
| `hexstrike/mcp_servers/registry.py` | `register_class`, `get_class`, `all_classes`, `clear` |
| `hexstrike/api/routes/agents.py` | Use `AgentRegistry.instantiate`; top-level `AgentContext` import |
| `hexstrike/api/routes/tools.py` | Use `ToolRegistry.invoke`; safe default params |
| `hexstrike/api/routes/mcp.py` | Added `connect`/`disconnect`; lists `classes` and `servers` |
| `tests/unit/test_registries.py` | **New** |
| `tests/unit/test_mcp_registry.py` | **New** |
| `tests/integration/test_api_tools.py` | **New** |
| `tests/integration/test_api_agents.py` | **New** |
| `tests/integration/test_api_mcp.py` | **New** |

No files were renamed or deleted. No external dependencies were added — all fixes use packages already in `requirements.txt` / `pyproject.toml`.

---

## 4. Verification

```text
$ python -m pytest -v
============================= test session starts =============================
platform win32 -- Python 3.14.4, pytest-9.0.3
collected 30 items

tests\e2e\test_agent_flow.py .                                           [  3%]
tests\integration\test_api_agents.py ....                                [ 16%]
tests\integration\test_api_health.py .                                   [ 20%]
tests\integration\test_api_mcp.py ..                                     [ 26%]
tests\integration\test_api_tools.py ...                                  [ 36%]
tests\unit\test_calculator.py ..                                         [ 43%]
tests\unit\test_mcp_registry.py .....                                    [ 60%]
tests\unit\test_registries.py ......                                     [ 80%]
tests\unit\test_settings.py ..                                           [ 86%]
tests\unit\test_text_utils.py ....                                       [100%]

======================== 30 passed, 1 warning in 1.64s ========================
```

Live uvicorn smoke test:

```text
uvicorn listening on http://127.0.0.1:65095
GET /health             -> 200 {"status":"ok","version":"0.1.0"}
GET /api/v1/agents/     -> 200 {"agents":["research","code"]}
uvicorn shut down cleanly
```

Registry state at import time:

```text
Agents registered:        ['code', 'research']
Tools registered:         ['calculator', 'http', 'search']
MCP classes registered:   ['filesystem', 'git']
```

All HTTP routes:

```text
GET  /openapi.json
GET  /docs
GET  /docs/oauth2-redirect
GET  /redoc
GET  /health
GET  /ready
GET  /api/v1/agents/
POST /api/v1/agents/{name}/invoke
GET  /api/v1/tools/
POST /api/v1/tools/{name}/invoke
GET  /api/v1/mcp/
POST /api/v1/mcp/{name}/connect
POST /api/v1/mcp/{name}/disconnect
GET  /api/v1/mcp/{name}/tools
POST /api/v1/mcp/{name}/call/{tool}
```

---

## 5. NVIDIA NIM provider support (added 2026-06-10)

The following provider-layer work was added on top of the previous audit:

### What was added

| File | Purpose |
|---|---|
| `hexstrike/providers/base.py` | `LLMProvider` ABC + `Message` / `ChatRequest` / `ChatResponse` / `Usage` value types + `ProviderError` hierarchy |
| `hexstrike/providers/openai_compat.py` | Generic OpenAI-compatible HTTP client (lazy `httpx.AsyncClient`, error mapping) |
| `hexstrike/providers/nvidia.py` | `NVIDIAProvider` for NIM; default catalogue of four models; alias → upstream-id translation |
| `hexstrike/providers/registry.py` | `ProviderRegistry` (mirrors `AgentRegistry` semantics) |
| `hexstrike/providers/router.py` | `ModelRouter` supporting `provider:model`, default provider, and table overrides |
| `hexstrike/providers/config.py` | `load_config("configs/app.yaml")` -> `ModelRouter` |
| `hexstrike/providers/__init__.py` | Public API, auto-imports concrete providers |
| `configs/app.yaml` | New: provider catalogue + routing table |
| `hexstrike/api/routes/providers.py` | `GET /api/v1/providers/`, `GET /api/v1/providers/models`, `POST /api/v1/providers/chat` |
| `hexstrike/core/config.py` | `default_llm_provider`, `nvidia_api_key`, `nvidia_base_url`, `providers_config_path` |
| `.env.example` | Documents `NVIDIA_API_KEY` and `NVIDIA_BASE_URL` |
| `hexstrike/agents/research_agent.py` | Uses router if injected, falls back to stub |
| `hexstrike/agents/code_agent.py` | Same: router-aware with stub fallback |
| `docs/providers.md` | Provider-layer documentation |
| `docs/adr/0002-nvidia-nim-as-default-provider.md` | ADR for the choice of NIM |
| `examples/nvidia_nim_chat.py` | End-to-end chat example |

### Models supported (curated)

| Alias | Upstream |
|---|---|
| `qwen3-coder-480b-a35b-instruct` | `qwen/qwen3-coder-480b-a35b-instruct` |
| `deepseek-v3` | `deepseek-ai/deepseek-v3` |
| `deepseek-r1` | `deepseek-ai/deepseek-r1` |
| `llama-3.3-70b-instruct` | `meta/llama-3.3-70b-instruct` |

### Tests added (26 new, total **56 passed**)

- `tests/unit/test_providers_base.py` — value types, ABC, auth check
- `tests/unit/test_nvidia_provider.py` — model catalogue, alias resolution, env loading

- `tests/unit/test_provider_router.py` — `provider:model`, default-provider fallback, table overrides
- `tests/unit/test_provider_config.py` — YAML loader, env-var resolution, disabled-providers, missing-file handling
- `tests/integration/test_api_providers.py` — `GET /providers/`, `GET /providers/models`, `POST /providers/chat` (404 path)

Final result: **56 passed, 0 failed** in ~12 s.

### Verification (NVIDIA provider)

```text
classes: ['nvidia']
models: ['qwen3-coder-480b-a35b-instruct', 'deepseek-v3', 'deepseek-r1', 'llama-3.3-70b-instruct']
resolved qwen3: qwen/qwen3-coder-480b-a35b-instruct
```

---

## 6. Remaining TODOs (intentionally out of scope for this audit)

1. **Real search provider** for `SearchTool` — currently a stub.
2. **OpenTelemetry exporter** wired up (`enable_tracing=True` is plumbed through settings but the OTLP exporter is not yet installed by default).
3. **Authentication middleware** on the FastAPI app — the `SECRET_KEY` is configured but no auth dependency is wired up.
4. **Persistent MCP connection pool** — currently MCP servers are connected on demand; a long-lived pool would be appropriate for production.
5. **CI cache warm-up** — the `pip` cache key in `.github/workflows/ci.yml` only uses Python version, not the lock file (we don't yet have one).
6. **`uv.lock` / `poetry.lock`** — `pyproject.toml` is currently the single source of truth; a lock file would make CI deterministic.
7. **Streaming responses** — `LLMProvider.stream` is implemented as a one-shot fallback; the real NIM path could be upgraded to true SSE streaming.

None of these block tests or runtime startup.
