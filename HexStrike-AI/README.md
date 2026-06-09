# HexStrike AI

> Production-grade AI agent framework with MCP server integration, multi-agent orchestration, and extensible tool registry.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Docker](https://img.shields.io/badge/docker-ready-blue.svg)](docker/)

## Overview

HexStrike AI is a modular, production-ready framework for building, orchestrating, and deploying AI agents powered by the Model Context Protocol (MCP). It provides a unified interface for prompt management, tool registration, multi-agent workflows, and comprehensive observability.

## Features

- 🧠 **Multi-Agent Orchestration** — Coordinate specialized agents for complex workflows
- 🔌 **MCP Server Integration** — First-class support for Model Context Protocol servers
- 🛠️ **Extensible Tool Registry** — Drop-in tools with schema validation and sandboxing
- 📝 **Prompt Engineering** — Versioned templates, chains, and example libraries
- 📊 **Built-in Reporting** — Structured outputs, logs, and analytics
- 🐳 **Docker-First** — Multi-stage builds, compose stacks, and Kubernetes manifests
- 🧪 **Tested & Typed** — Strict typing, full test pyramid (unit/integration/e2e)
- 🔐 **Secure by Default** — Secrets management, auth middleware, and audit logging

## Quick Start

```bash
# Clone and install
git clone https://github.com/your-org/hexstrike-ai.git
cd hexstrike-ai

# Set up environment
make setup   # or: python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt

# Run locally
make run     # or: python -m hexstrike

# Run with Docker
docker compose up -d
```

## Project Structure

```
HexStrike-AI/
├── hexstrike/                 # Main Python package
│   ├── core/                  # Core engine, config, runtime
│   ├── agents/                # Agent implementations
│   ├── tools/                 # Tool registry and adapters
│   ├── mcp_servers/           # MCP server definitions
│   ├── api/                   # HTTP / WebSocket API layer
│   └── utils/                 # Shared utilities
├── prompts/                   # Prompt templates, chains, examples
├── reports/                   # Generated reports and analytics
├── tests/                     # Unit, integration, e2e tests
├── docs/                      # Architecture, API, guides, ADRs
├── docker/                    # Dockerfiles and compose stacks
├── .github/                   # CI/CD workflows and templates
├── scripts/                   # Operational scripts
├── configs/                   # Environment-specific configs
├── data/                      # Datasets and model artifacts
├── logs/                      # Application logs
├── examples/                  # Usage examples
├── notebooks/                 # Jupyter exploration
└── benchmarks/                # Performance benchmarks
```

## Documentation

- [Architecture Overview](docs/architecture/overview.md)
- [API Reference](docs/api/reference.md)
- [Development Guide](docs/guides/development.md)
- [Deployment Guide](docs/guides/deployment.md)
- [ADRs](docs/adr/)

## Contributing

See [CONTRIBUTING.md](.github/CONTRIBUTING.md) and our [Code of Conduct](.github/CODE_OF_CONDUCT.md).

## License

MIT © HexStrike AI Contributors
