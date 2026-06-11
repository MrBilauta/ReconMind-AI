# HexStrike Demo Fixtures Suite

Welcome to the HexStrike demo fixture suite. This directory contains realistic vulnerable applications and their secure equivalents across multiple programming languages, providing targets for validating security audits, benchmarking, and CI/CD security gate testing.

## Directory Structure

```text
demo/
├── python/          # Python SQLite injection, shell command execution, unsafe pickle load
├── javascript/      # JS dynamic queries, child_process Command Injection, fs Path Traversal
├── typescript/      # Typed TS implementations corresponding to Javascript vulnerabilities
├── php/             # PHP shell_exec execution, SQL concats, file_get_contents Traversal
├── go/              # Go exec.Command injection, SQL formatted queries, http.Get SSRF
├── screenshots/     # Guide for capturing screenshot artifacts
└── README.md        # This guide
```

---

## How to Scan the Examples

Ensure you have HexStrike installed locally in development mode:

```bash
pip install -e .
```

### 1. Perform a Security Audit Scan

To scan one of the vulnerable apps (for example, Python):

```bash
hexstrike security-audit --file demo/python/vulnerable_app.py --output-name python-scan-report
```

#### Expected CLI Output:
```text
Scanned 1 file(s) across python. Identified 2 critical, 3 high, 1 medium, 0 low findings.
Risk score: 100/100.

## Finding
Title: Command Injection
Severity: Critical
CWE: CWE-78
OWASP Mapping: A03:2021-Injection
...
Saved report: reports/outputs/python-scan-report.md
```

To run a directory-wide scan checking all languages together:

```bash
hexstrike security-audit --directory demo/ --output-name all-languages-report
```

---

## Example CLI Tool Command Usages

### 1. Vulnerability Explanation (`explain-vulnerability`)

Request the detailed security reasoning, CVSS vectors, and secure alternatives for a finding:

```bash
hexstrike explain-vulnerability --type "SQL Injection" --file demo/python/vulnerable_app.py --line 10
```

#### Example Output:
```text
Vulnerability Explanation:
Constructing SQL queries dynamically using string formatting, concatenation, or f-strings allows query manipulation.

Exploitation Scenario:
An attacker can input `' OR '1'='1` or similar payloads to bypass input validation and manipulate database operations.

Secure Alternative:
Use parameterized execution where inputs are passed as separate tuple arguments.
...
CWE: CWE-89 | OWASP: A03:2021-Injection | CVSS: 8.8
```

### 2. Generate Safe Code Fix (`generate-fix`)

Generate secure, compilation-validated replacement code for the vulnerability:

```bash
hexstrike generate-fix --type "SQL Injection" --file demo/python/vulnerable_app.py --line 10
```

#### Example Output:
```python
def process_login(username):
    # Parameterized SQL query
    db = sqlite3.connect("users.db")
    query = "SELECT * FROM users WHERE username = ?"
    cursor = db.execute(query, (username,))
    return cursor.fetchall()
```

### 3. Generate Secure Diff Patch (`generate-patch`)

Compute a unified diff patch between the vulnerable code and the proposed fix:

```bash
hexstrike generate-patch --type "SQL Injection" --file demo/python/vulnerable_app.py --line 10
```

#### Example Output:
```diff
--- a/vulnerable_app.py
+++ b/vulnerable_app.py
@@ -10,3 +10,4 @@
-    query = f"SELECT * FROM users WHERE username = '{username}'"
-    cursor = db.execute(query)
+    query = "SELECT * FROM users WHERE username = ?"
+    cursor = db.execute(query, (username,))
```

---

## Security Gates in CI/CD

To fail a build/PR if any Critical or High vulnerability is found in the demo apps:

```bash
hexstrike security-audit --directory demo/python/ --fail-on High
```

Exit code will be `1` with a warning message detailing the gate failure findings.
