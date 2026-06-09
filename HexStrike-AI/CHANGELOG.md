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

## [0.1.0] - 2026-06-09

### Added
- First public release.
