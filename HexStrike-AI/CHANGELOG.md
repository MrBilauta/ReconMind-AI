# Changelog

All notable changes to HexStrike AI are documented here.
This project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- Initial project scaffold: package layout, FastAPI app, agent/tool/MCP registries.
- Default agents: `research`, `code`.
- Default tools: `calculator` (safe AST), `http`, `search` (stub).
- Example MCP servers: `filesystem` (sandboxed), `git` (read-only).
- Multi-stage Docker build and compose stack (api, nginx, prometheus, grafana).
- CI workflow (lint, type-check, test, docker build/smoke).
- Documentation: index, architecture, API reference, dev & deploy guides, ADRs.

## [1.0.0] - 2026-06-11

### Added
- **AST Taint Scanning Engine** for Python, resolving user sources to sinks.
- **Multi-Language Rule Sets** covering JavaScript, TypeScript, PHP, and Go.
- **NVIDIA NIM LLM Orchestration Routing** (Qwen3-Coder, DeepSeek-R1, Llama 3.3).
- **Self-Scanning Patch Validation** recursive logic.
- **SARIF v2.1.0 Export** for GitHub Advanced Security alerts.
- **Slate-Dark Interactive HTML Dashboards** with charts and dials.
- **FastAPI AI Security Endpoints** (`/api/v1/explain-vulnerability`, `/api/v1/generate-fix`, `/api/v1/generate-patch`).
- **Typer CLI commands** matching the AI endpoints.
- **CI/CD Build Gates** via `--fail-on` options.
- **Comprehensive Demo Suite** containing vulnerable & fixed app examples across Go, JS, TS, PHP, Python.

### Fixed
- Unreachable dead code pruned from scan workflow execution paths.
- Shadowned variables warnings in loader module.

## [0.1.0] - 2026-06-09

### Added
- First public release.
