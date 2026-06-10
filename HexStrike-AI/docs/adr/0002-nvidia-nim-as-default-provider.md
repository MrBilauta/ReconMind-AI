# ADR-0002: NVIDIA NIM as the default LLM provider

## Status
Accepted

## Context
HexStrike needs a default LLM provider for its first-class agents
(`research`, `code`). We wanted one that:

- Is OpenAI-compatible (so any number of additional vendors can be added by
  subclassing `OpenAICompatProvider`).
- Hosts a useful, current model catalogue (Qwen3 Coder, DeepSeek, Llama 3.3
  70B).
- Authenticates with a simple bearer token from an environment variable.
- Is reachable from cloud and on-prem deployments.

NVIDIA NIM's `integrate.api.nvidia.com` endpoint satisfies all of these.

## Decision
- `NVIDIAProvider` is the default provider, registered as `@ProviderRegistry.register("nvidia")`.
- The default `configs/app.yaml` lists four curated models on NIM:
  - `qwen3-coder-480b-a35b-instruct`
  - `deepseek-v3`
  - `deepseek-r1`
  - `llama-3.3-70b-instruct`
- The API key is read from `NVIDIA_API_KEY` (also accepted via the YAML
  `api_key` field or passed to the constructor).
- Model resolution happens at the provider level (`NVIDIAProvider.resolve_model_id`)
  so callers can use the short alias everywhere.

## Consequences
- Users get a working out-of-the-box provider as soon as they set
  `NVIDIA_API_KEY`.
- Other vendors (OpenAI, Groq, Together, vLLM, llama.cpp) can be added by
  subclassing `OpenAICompatProvider` and updating `configs/app.yaml`.
- The framework never hard-codes a vendor — the abstraction is the API
  contract.
