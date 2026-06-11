# Quick Start Guide

This guide details the setup and configuration required to run security audits with HexStrike.

## Prerequisites

Before installing, ensure you have:
* Python `3.11` or higher.
* Git installed.
* Optional: An NVIDIA NIM API key for AI reasoning. Set this in your environment:
  ```bash
  export NVIDIA_API_KEY="nvapi-..."
  ```

## Installation

### 1. Development (Editable) Installation
We recommend installing in development mode inside a virtual environment:

```bash
# Clone the repository
git clone https://github.com/your-org/hexstrike-ai.git
cd hexstrike-ai

# Set up virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies and package in editable mode
pip install -e ".[dev,mcp]"
```

### 2. Verify Installation
Ensure that the CLI entrypoint works correctly:

```bash
hexstrike --help
```

---

## Running Scans

### Heuristics & Taint Scan
To scan a target folder and save reports:

```bash
hexstrike security-audit --directory demo/ --output-name initial-audit
```

This will run the static analysis engine, analyze files concurrently, and save:
* `reports/outputs/initial-audit.md` (Markdown summary)
* `reports/outputs/initial-audit.json` (JSON database dump)
* `reports/outputs/initial-audit.html` (Interactive slate dashboard)
* `reports/outputs/initial-audit.sarif` (SARIF security results exchange file)

### Fail-On Severity Gates (CI/CD)
To fail builds in pull requests if any High or Critical findings are found:

```bash
hexstrike security-audit --directory demo/python/ --fail-on High
```
If an issue is found, the CLI will output the failing findings and exit with status code `1`.
