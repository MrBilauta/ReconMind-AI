# HexStrike Product Roadmap

This document outlines recommended features, enhancements, and integrations planned for future releases of HexStrike.

---

## 🚀 v1.1.0 — Extensible AST & Inter-File Analysis
* **JavaScript/TypeScript AST Taint Propagation**: Move JS/TS scanning from regular expression heuristics to concrete AST tracking (using Esprima/Babel AST format parses).
* **Inter-File Taint Tracking**: Add module dependency resolution to track taint across import statements in multiple files.
* **Additional Sinks & Rules**: Add support for:
  * Prototype Pollution (JS/TS)
  * XML External Entity (XXE) Injection
  * Cross-Site Scripting (XSS) in templating engines

---

## 🧠 v1.2.0 — Local LLM & Multi-Provider Support
* **Local Ollama Integration**: Allow routing security reviews and reasoning to locally-hosted models (e.g. Llama 3 Coder, DeepSeek-Coder-R1-Distill) via Ollama, removing active internet API key dependencies.
* **Anthropic & OpenAI Providers**: Add built-in provider classes for Claude 3.5 Sonnet and GPT-4o to give users flexibility.
* **Model Router Auto-Benchmarking**: Introduce a diagnostic script that runs a subset of test cases against active providers and picks the highest confidence reasoning model automatically.

---

## 🔌 v2.0.0 — IDE Plugins & Live Scanning
* **VS Code & JetBrains Extensions**: Build lightweight IDE extensions that run scan rules live as code is written, highlighting tainted variables and offering "Apply Patch" actions directly inside the editor.
* **Real-time File Watcher**: Introduce a `hexstrike watch` daemon command that triggers audits on file modifications.
* **Interactive Dashboard Exploit Visualizer**: Enhance the HTML dashboard with a visual flowchart demonstrating step-by-step how taint propagates from source input parameters to vulnerable sinks.
