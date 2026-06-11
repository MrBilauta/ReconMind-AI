# Demo Fixture Walkthrough

This guide walks through running the security scanner against the demo fixtures and inspecting the vulnerability reports.

## Structure of the Demo Suite

The `demo/` folder contains realistic applications containing deliberate vulnerabilities across 5 target languages:
* **Python** (`demo/python/`) — sqlite3 query concatenation (SQL Injection), `os.system` execution (Command Injection), `pickle.loads` deserialization, unvalidated `requests.get` requests (SSRF), MD5 encryption (Weak Crypto), and hardcoded credential keys.
* **JavaScript** (`demo/javascript/`) — dynamic query templates, `child_process.exec` execution, relative `fs.readFile` (Path Traversal), `axios.get` SSRF, MD5, and hardcoded tokens.
* **TypeScript** (`demo/typescript/`) — strictly-typed counterparts to the JavaScript findings.
* **PHP** (`demo/php/`) — PDO parameter omissions, command concat, `file_get_contents` path injection, cURL SSRF, MD5, and hardcoded secrets.
* **Go** (`demo/go/`) — `exec.Command` invoking shells, dynamic SQL strings, `os.Open` path traversal, `http.Get` SSRF, MD5, and hardcoded Slack credentials.

Each language directory contains:
1. `vulnerable_app.<ext>` — The target application source containing security findings.
2. `fixed_app.<ext>` — The corrected version showcasing secure coding patterns.
3. `expected_findings.md` — Detail sheets showing expected severity, CWE, and OWASP.

---

## Walking Through the Scan

### 1. Perform Directory Scan
Scan the Python demo app:

```bash
hexstrike security-audit --file demo/python/vulnerable_app.py --output-name python-findings
```

### 2. Check the Outputs
* Inspect the Markdown summary at `reports/outputs/python-findings.md` to see the severity counts.
* Open the HTML dashboard `reports/outputs/python-findings.html` in your browser. Expand individual cards to view reproduction notes.
* View `reports/outputs/python-findings.sarif` to verify structural compliance.

### 3. Generate Fixes and Patches
Run the CLI patch generator against the SQL Injection on line 12:

```bash
hexstrike generate-patch --type "SQL Injection" --file demo/python/vulnerable_app.py --line 12
```

This returns a clean unified diff that replaces the dynamic query formatting with parameterized queries:

```diff
--- a/vulnerable_app.py
+++ b/vulnerable_app.py
@@ -10,3 +10,4 @@
-    query = f"SELECT * FROM users WHERE username = '{username}'"
-    cursor = db.execute(query)
+    query = "SELECT * FROM users WHERE username = ?"
+    cursor = db.execute(query, (username,))
```
