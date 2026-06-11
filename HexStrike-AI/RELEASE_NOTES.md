# Release Notes — HexStrike v1.0.0

We are proud to announce the first major stable release of **HexStrike AI v1.0.0**, a production-grade multi-agent AI security scanner and auditing framework.

---

## 🌟 Key Features

* **AST Taint Scanning (Python)**: Recursively traces variables from inputs/environment sources to dangerous execution/injection sinks, avoiding plain text matches and reducing false positives.
* **Multi-Language Detection Rules**: High-speed, high-recall scanning coverage for **Python, JavaScript, TypeScript, PHP, and Go** targeting:
  * SQL Injection
  * Command Injection
  * Path Traversal
  * Server-Side Request Forgery (SSRF)
  * Unsafe Deserialization
  * Hardcoded Secrets & Credentials
  * Weak Cryptography algorithms (MD5/SHA-1)
* **NVIDIA NIM AI Orchestration**: Multi-model agent pipeline routing utilizing:
  * `qwen3-coder-480b-a35b-instruct` (Code Review & Proposed Fixes)
  * `deepseek-r1` (Threat Reasoning, Exploitability, and CVSS calculations)
  * `llama-3.3-70b-instruct` (Executive Summary Formatting)
* **Self-Scanning Patch Validation**: Rejects generated fixes if they contain Python syntax compilation exceptions or if recursive scans detect remaining vulnerabilities or new High/Critical findings.
* **SARIF v2.1.0 Exports**: Direct JSON report standard schemas ready to upload to GitHub Repository security scanning alerts.
* **Slate-Dark HTML Dashboards**: Professional themed reports with metrics charts, distribution dials, and collapsible, detailed vulnerability cards.
* **Typer CLI & FastAPI endpoints**: Comprehensive command line tools and web API server for audits, patch creation, code fixing, and explanations.

---

## 📊 Benchmarks (5,000 files)
HexStrike features parallel processing to analyze codebases concurrently:
* **100 files**: scanned in **1.6 seconds** (~62.0 files/second), peak memory: 51.9 MB
* **1,000 files**: scanned in **6.6 seconds** (~151.0 files/second), peak memory: 64.4 MB
* **5,000 files**: scanned in **30.1 seconds** (~166.2 files/second), peak memory: 87.6 MB

---

## 🔍 Detection Coverage & Supported Sinks

| Language | SQL Injection | Command Injection | Path Traversal | SSRF | Weak Hashing |
|---|---|---|---|---|---|
| **Python** | sqlite3 execution | `os.system`, `subprocess` (shell=True) | `open()`, `Path()` | `requests`, `urllib` | `md5`, `sha1` |
| **JavaScript** | `db.query` concats | `child_process.exec` | `fs.readFile` | `axios`, `fetch` | `md5`, `sha1` |
| **TypeScript** | `db.query` templates | `child_process.exec` | `fs.readFile` | `axios`, `fetch` | `md5`, `sha1` |
| **PHP** | `$db->query` | `shell_exec`, `system` | `file_get_contents` | cURL execution | `md5` |
| **Go** | `db.Query` | `exec.Command` | `os.Open` | `http.Get` | `md5` |

---

## ⚠️ Known Limitations

1. **Static Analysis Heuristics**: Multi-language checking (JS/TS/PHP/Go) relies on precise regular expressions rather than full parser compilers, which can trigger edge-case false positives on commented code.
2. **Synchronous AST Taint**: The AST scanner propagates variable assignments sequentially within single source files, but does not perform inter-file class dependency tracing.
3. **NVIDIA NIM Fallback**: When `NVIDIA_API_KEY` is not present in the environment variables, the system falls back to rule-based mock responses.
