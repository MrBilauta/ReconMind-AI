# Vulnerabilities

## Finding

Title: Hardcoded Secrets
Severity: High
CWE: CWE-798
OWASP: A07:2021-Identification and Authentication Failures
Why vulnerable: The Slack token is hardcoded in a global constant assignment, exposing it to repository watchers.
Expected detection: Pattern scanning match on token/key string formats.

## Finding

Title: Command Injection
Severity: Critical
CWE: CWE-78
OWASP: A03:2021-Injection
Why vulnerable: Executes user inputs within a shell via `exec.Command` invoking `sh -c`.
Expected detection: Pattern scanning match on `exec.Command`.

## Finding

Title: SQL Injection
Severity: High
CWE: CWE-89
OWASP: A03:2021-Injection
Why vulnerable: Concatenates user-controlled string formatting via `fmt.Sprintf` directly inside the database query.
Expected detection: Pattern scanning match on `db.Query` combined with `fmt.Sprintf`.

## Finding

Title: Path Traversal
Severity: High
CWE: CWE-22
OWASP: A01:2021-Broken Access Control
Why vulnerable: Direct unvalidated file system file retrieval via `os.Open` allowing relative inputs.
Expected detection: Pattern scanning match on `os.Open`.

## Finding

Title: SSRF
Severity: Medium
CWE: CWE-918
OWASP: A10:2021-Server-Side Request Forgery
Why vulnerable: Requests arbitrary HTTP URLs supplied by untrusted input strings.
Expected detection: Pattern scanning match on `http.Get`.

## Finding

Title: Weak Crypto
Severity: Medium
CWE: CWE-328
OWASP: A02:2021-Cryptographic Failures
Why vulnerable: Uses MD5 which is cryptographically broken and vulnerable to collision attacks.
Expected detection: Pattern scanning match on `md5.New()`.
