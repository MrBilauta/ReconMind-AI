# Providers & Model Routing

HexStrike ships with a pluggable LLM provider layer. The default backend is
[NVIDIA NIM](https://docs.api.nvidia.com/) (an OpenAI-compatible API), but
the same abstraction works with any vendor that exposes an
`/v1/chat/completions` endpoint.

## Concepts

| Component | Role |
|---|---|
| `LLMProvider` (ABC) | Base class. Defines `chat()`, `stream()`, `models()`. |
| `OpenAICompatProvider` | Concrete implementation that talks OpenAI-compatible HTTP. |
| `NVIDIAProvider` | Pre-configured subclass pointing at `https://integrate.api.nvidia.com/v1`. |
| `ProviderRegistry` | Tracks provider *classes* and *instances* (mirrors `AgentRegistry`). |
| `ModelRouter` | Resolves a logical model name (e.g. `qwen3-coder-480b-a35b-instruct`) to a concrete provider + upstream model id. |

## Built-in models (NVIDIA NIM)

| Alias | Upstream ID |
|---|---|
| `qwen3-coder-480b-a35b-instruct` | `qwen/qwen3-coder-480b-a35b-instruct` |
| `deepseek-v3` | `deepseek-ai/deepseek-v3` |
| `deepseek-r1` | `deepseek-ai/deepseek-r1` |
| `llama-3.3-70b-instruct` | `meta/llama-3.3-70b-instruct` |

Aliases are translated to the upstream id inside `NVIDIAProvider._payload`
so the rest of the codebase can refer to them by their short names.

## Configuration

The single source of truth is `configs/app.yaml`. The shape is:

```yaml
providers:
  default: nvidia
  nvidia:
    class: hexstrike.providers.nvidia:NVIDIAProvider
    enabled: true
    api_key: null      # falls back to $NVIDIA_API_KEY
    base_url: https://integrate.api.nvidia.com/v1
    timeout: 60
    models:
      qwen3-coder-480b-a35b-instruct: qwen/qwen3-coder-480b-a35b-instruct
      # ...

routing:
  code-agent:
    provider: nvidia
    model: qwen3-coder-480b-a35b-instruct
  research-agent:
    provider: nvidia
    model: deepseek-v3
  default-llm:
    provider: nvidia
    model: llama-3.3-70b-instruct
```

Loading it:

```python
from hexstrike.providers import load_config
router = load_config("configs/app.yaml")
response = await router.chat(ChatRequest(
    model="code-agent",
    messages=[Message(role="user", content="Refactor this function")],
))
```

The loader:

1. Reads the YAML.
2. For each provider under `providers:` (other than `default`),
   instantiates the configured class.
3. Registers each instance in `ProviderRegistry`.
4. Builds a `ModelRouter` and seeds it with the provider's models plus
   any extra aliases from the `routing:` block.

## Authentication

The API key is read from:

1. The `api_key` field in `configs/app.yaml` (recommended for local dev only).
2. The `${PROVIDER_NAME}_API_KEY` environment variable.
3. The `NVIDIA_API_KEY` environment variable, used as a default by `NVIDIAProvider`.

```bash
export NVIDIA_API_KEY="nvapi-..."
```

## Adding a new provider

```python
# hexstrike/providers/my_provider.py
from hexstrike.providers.openai_compat import OpenAICompatProvider
from hexstrike.providers.registry import ProviderRegistry

@ProviderRegistry.register("myco")
class MyCoProvider(OpenAICompatProvider):
    name = "myco"
    default_base_url = "https://api.myco.example/v1"
    def models(self) -> list[str]:
        return ["myco-7b", "myco-13b"]
```

Then add an entry to `configs/app.yaml`:

```yaml
providers:
  default: nvidia
  myco:
    class: hexstrike.providers.my_provider:MyCoProvider
    enabled: true
    api_key: ${MYCO_API_KEY}
```

## API

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/v1/providers/` | List registered provider classes and instances. |
| `GET` | `/api/v1/providers/models` | All known models, grouped by provider, plus the router table. |
| `POST` | `/api/v1/providers/chat` | Route a chat request to the appropriate provider. |

### `POST /api/v1/providers/chat`

```json
{
  "model": "code-agent",
  "messages": [
    { "role": "system", "content": "You are a senior engineer." },
    { "role": "user", "content": "Refactor this function…" }
  ],
  "temperature": 0.2,
  "max_tokens": 512
}
```

Returns:

```json
{
  "model": "qwen/qwen3-coder-480b-a35b-instruct",
  "content": "...",
  "finish_reason": "stop",
  "usage": { "prompt_tokens": 23, "completion_tokens": 412, "total_tokens": 435 }
}
```

## Error model

| HTTP | Cause |
|---|---|
| `404` | No provider can serve the requested model. |
| `502` | The provider returned a non-2xx response (e.g. rate limit, network error). |
| `500` | Internal error (e.g. malformed response). |

`ProviderError`, `ProviderAuthError`, and `ProviderRateLimitError` are
exported from `hexstrike.providers` for programmatic use.
