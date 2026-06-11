# HexStrike AI

> Production-grade multi-agent AI security scanner and auditing framework. Powered by Model Context Protocol (MCP) integration, AST Taint analysis, and NVIDIA NIM multi-model routing.

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

---

## 📖 Overview

HexStrike AI is a state-of-the-art security auditing engine designed to analyze codebases for critical vulnerabilities. It couples a high-precision AST Taint engine with specialized LLM reasoning agents routed via NVIDIA NIM to perform static code analysis, explain vulnerabilities, generate secure fixes, and compile unified diff patches automatically.

### Architecture Diagram

The multi-agent execution pipeline coordinates static analysis and LLM routing sequentially to produce machine-readable database logs and premium HTML reports:

```mermaid
graph TD
    A[Source Code / Git Targets] --> B[ReconAgent]
    B -->|Maps Files & Entrypoints| C[ResearchAgent]
    C -->|Runs AST Scanner & Pattern Rules| D[CodeAgent AI Review]
    D -->|Qwen Coder 480B: Code Review| E[Security Reasoning]
    E -->|DeepSeek R1: Exploitability & Confidence| F[ReportAgent]
    F -->|Llama 3.3 70B: Report Compilation| G[Multi-Format Reports]
    G -->|Markdown Report| H[reports/outputs/security-audit-*.md]
    G -->|JSON Database| I[reports/outputs/security-audit-*.json]
    G -->|HTML Dashboard| J[reports/outputs/security-audit-*.html]
    G -->|SARIF Export| K[reports/outputs/security-audit-*.sarif]
```

---

## ⚡ Key Features

* 🧠 **AST Taint Propagation (Python)** — High-precision tracking of user-controlled sources (`request.args`, `request.json`, `input()`, `os.environ`) to vulnerable sinks (`eval()`, `os.system()`, `sqlite3.execute()`, `open()`, `requests.get()`).
* 🔌 **Multi-Language Pattern Rules** — High-speed heuristics detecting Command Injection, SQL Injection, Path Traversal, SSRF, and Weak Cryptography in **Python, JavaScript, TypeScript, PHP, and Go**.
* 🤖 **NVIDIA NIM Multi-Model Routing** — Splits reasoning workloads across specialized models:
  * **Qwen3-Coder-480B** for secure code review and patch candidates.
  * **DeepSeek-R1** for threat modeling, exploitability calculations, and false-positive filtering.
  * **Llama 3.3 70B** for compiling the executive summary and risk assessment notes.
* 🛡️ **Self-Scanning Patch Validation** — Validates generated fixes against syntax compile checks and runs AST and pattern rule verification recursive scans to reject fixes introducing new vulnerabilities.
* 📦 **SARIF v2.1.0 Export** — Out-of-the-box static analysis interchange export for integration with GitHub Advanced Security code scanning alerts.
* 📊 **Premium Slate-Dark Dashboards** — Generates responsive slate-themed HTML dashboards with HSL tailored color schemes, risk level dials, distributions, and collapsible detail cards.

---

## 🚀 Installation & Quick Start

### 1. Requirements
* Python `>= 3.11`
* Optional: NVIDIA NIM API Key (`NVIDIA_API_KEY`) to enable AI Reasoning.

### 2. Local Setup
```bash
# Clone the repository
git clone https://github.com/your-org/hexstrike-ai.git
cd hexstrike-ai

# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install editable package with dev dependencies
pip install -e ".[dev]"
```

### 3. Run Your First Scan
```bash
# Run audit scan on a file
hexstrike security-audit --file demo/python/vulnerable_app.py --output-name python-scan-report

# Run audit scan on a directory
hexstrike security-audit --directory demo/ --output-name all-languages-scan
```

---

## 🛠️ CLI Reference

HexStrike exposes direct Typer commands:

### `security-audit`
Perform a full security scan.
```bash
hexstrike security-audit --directory <path> [--fail-on High] [--output-name report-name]
```
* `--fail-on`: Exits with code 1 if findings equal or exceed the specified severity (e.g. Critical, High, Medium, Low). Perfect for CI/CD gates.

### `explain-vulnerability`
Fetch detailed risk reasoning and CVSS estimate metrics.
```bash
hexstrike explain-vulnerability --type "SQL Injection" --file demo/python/vulnerable_app.py --line 12
```

### `generate-fix`
Generate a safe, syntactically correct code snippet replacement.
```bash
hexstrike generate-fix --type "SQL Injection" --file demo/python/vulnerable_app.py --line 12
```

### `generate-patch`
Generate a unified diff patch to directly apply the fix.
```bash
hexstrike generate-patch --type "SQL Injection" --file demo/python/vulnerable_app.py --line 12
```

---

## 🌐 FastAPI API Reference

HexStrike runs an HTTP server hosting FastAPI endpoints:

```bash
# Start the server
hexstrike serve --host 127.0.0.1 --port 8000
```

### Endpoints:
* `POST /api/v1/security-audit/` — Accepts a directory or file path. Returns a JSON database list of findings.
* `POST /api/v1/explain-vulnerability` — Accepts vulnerability type and source code. Returns description, exploit vector, and CVSS vector.
* `POST /api/v1/generate-fix` — Returns secure fixed code replacements.
* `POST /api/v1/generate-patch` — Returns unified diff patch format.
* `GET /health` — Returns application status and version.

---

## 📈 Performance & Scaling Benchmarks

HexStrike uses parallel scanning thread pools to analyze large codebases concurrently. Running performance tests on a standard system yields:
* **100 files**: scanned in **1.6 seconds** (~62.0 files/second), peak memory: 51.9 MB
* **1,000 files**: scanned in **6.6 seconds** (~151.0 files/second), peak memory: 64.4 MB
* **5,000 files**: scanned in **30.1 seconds** (~166.2 files/second), peak memory: 87.6 MB

---

## 📂 Documentation

* [Quick Start Guide](docs/quickstart.md) — Step-by-step setup and configurations.
* [Demo Fixture Walkthrough](docs/demo_walkthrough.md) — Details on running the test suites.
* [Architecture Overview](docs/architecture.md) — Deeper dive on AST taint propagation and LLM agent design.
