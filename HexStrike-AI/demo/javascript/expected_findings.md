# Vulnerabilities

## Finding

Title: Hardcoded Secrets
Severity: High
CWE: CWE-798
OWASP: A07:2021-Identification and Authentication Failures
Why vulnerable: Storing plain text tokens inside script variables leaks them.
Expected detection: Pattern scanning for assignment of credentials matching regular expressions.

## Finding

Title: Command Injection
Severity: Critical
CWE: CWE-78
OWASP: A03:2021-Injection
Why vulnerable: Spawns a shell via `exec()` which passes user-controlled parameters straight to OS command parsing.
Expected detection: Match pattern on `child_process.exec`.

## Finding

Title: SQL Injection
Severity: High
CWE: CWE-89
OWASP: A03:2021-Injection
Why vulnerable: Concatenating parameters into raw query execution bypasses safety compilation bounds.
Expected detection: Match pattern on `db.query` containing concatenations.

## Finding

Title: Path Traversal
Severity: High
CWE: CWE-22
OWASP: A01:2021-Broken Access Control
Why vulnerable: Reading files using dynamic relative inputs allows traversal to sensitive files like `/etc/passwd`.
Expected detection: Match pattern on `fs.readFile`.

## Finding

Title: SSRF
Severity: Medium
CWE: CWE-918
OWASP: A10:2021-Server-Side Request Forgery
Why vulnerable: Executes outgoing requests using Axios to unvalidated URL string inputs.
Expected detection: Match pattern on `axios.get`.

## Finding

Title: Weak Crypto
Severity: Medium
CWE: CWE-328
OWASP: A02:2021-Cryptographic Failures
Why vulnerable: Uses MD5 which is vulnerable to hash collisions.
Expected detection: Match pattern on `crypto.createHash('md5')`.
