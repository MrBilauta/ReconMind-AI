# HexStrike Fusion v2: Feature Matrix

This document maps individual features from the Upstream and Current repositories to their final implementations in **HexStrike Fusion v2**.

| Feature | Upstream (Repository A) | Current (Repository B) | Fusion Target (v2) | Status |
| :--- | :---: | :---: | :---: | :---: |
| **FastAPI Backend** | ❌ (Flask only) |  (v1.0.0 API) |  (WSGI mount under `/flask`) | **Merged** |
| **Flask Daemon Server** |  (Mono script) | ❌ |  (Mounted under FastAPI) | **Merged** |
| **MCP Server** |  (FastMCP) | ❌ |  (FastMCP Client to FastAPI) | **Integrated** |
| **AST Code Auditing** | ❌ |  (Python AST Scanner) |  (AST Scanner & Multi-Language) | **Retained** |
| **Multi-Language Regex** | ❌ |  (JS, TS, PHP, Go) |  (Supported in 11-stage pipeline) | **Retained** |
| **AI Explanation Engine** | ❌ |  (NVIDIA NIM NIM APIs) |  (DeepSeek-R1 + Qwen3-Coder) | **Retained** |
| **AI Patch Validation** | ❌ |  (AST compilation gates) |  (Automatic patch validator) | **Retained** |
| **SARIF Exporter** | ❌ |  (GitHub Code Scanning) |  (CWE/OWASP SARIF export) | **Retained** |
| **Offensive Tool Suite** |  (150+ tools) | ❌ |  (Exposed via `/flask/api/tools`) | **Merged** |
| **Intelligent Decision** |  (Decision Engine) | ❌ |  (Parameter Optimization active) | **Merged** |
| **Exploit Verification** |  (MSF/Angr verification) | ❌ |  (Integrated payload runner) | **Merged** |
| **Interactive Dashboard** | ❌ |  (Slate-theme HTML) |  (Unified static scan + fix dashboard) | **Retained** |
| **CI/CD Security Gate** | ❌ |  (GitHub Action gate) |  (Typer CLI `--fail-on` options) | **Retained** |
| **Demo Fixture Suite** | ❌ |  (Multi-language demo) |  (Verified fixtures in python/js/go) | **Retained** |
