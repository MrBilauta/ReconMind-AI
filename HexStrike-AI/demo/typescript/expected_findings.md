# Vulnerabilities

## Finding

Title: Hardcoded Secrets
Severity: High
CWE: CWE-798
OWASP: A07:2021-Identification and Authentication Failures
Why vulnerable: Credentials stored directly in variable declarations will leak via repository exposures.
Expected detection: Pattern match scanning on JWT key assignment.

## Finding

Title: Command Injection
Severity: Critical
CWE: CWE-78
OWASP: A03:2021-Injection
Why vulnerable: Uses `child_process.exec` on raw input commands.
Expected detection: Pattern matching for `exec` call.

## Finding

Title: SQL Injection
Severity: High
CWE: CWE-89
OWASP: A03:2021-Injection
Why vulnerable: Templates parameters dynamically within the query instruction.
Expected detection: Pattern scanning match on template literals inside `db.query`.

## Finding

Title: Path Traversal
Severity: High
CWE: CWE-22
OWASP: A01:2021-Broken Access Control
Why vulnerable: Opens files using relative, unvalidated dynamic paths.
Expected detection: Pattern scanning match on `fs.readFile`.

## Finding

Title: SSRF
Severity: Medium
CWE: CWE-918
OWASP: A10:2021-Server-Side Request Forgery
Why vulnerable: Executes outgoing request to client-defined target endpoint.
Expected detection: Pattern scanning match on `axios.get`.

## Finding

Title: Weak Crypto
Severity: Medium
CWE: CWE-328
OWASP: A02:2021-Cryptographic Failures
Why vulnerable: Uses broken MD5 hash algorithm.
Expected detection: Pattern scanning match on `crypto.createHash('md5')`.
