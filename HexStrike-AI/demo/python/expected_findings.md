# Vulnerabilities

## Finding

Title: Hardcoded Secrets
Severity: High
CWE: CWE-798
OWASP: A07:2021-Identification and Authentication Failures
Why vulnerable: The API key is stored directly in code as a literal string assignment, which can be checked into git repositories.
Expected detection: regular expression or AST pattern mapping identifying api key assignment.

## Finding

Title: SQL Injection
Severity: High
CWE: CWE-89
OWASP: A03:2021-Injection
Why vulnerable: User input `username` is directly concatenated into a dynamic SQL query string via f-string without parameterization.
Expected detection: AST Taint analysis tracing `username` parameter to `db.execute()`.

## Finding

Title: Command Injection
Severity: Critical
CWE: CWE-78
OWASP: A03:2021-Injection
Why vulnerable: User command input is passed directly to `os.system()` which invokes a shell interpreter.
Expected detection: AST Taint analysis tracing command arguments to `os.system()`.

## Finding

Title: Unsafe Deserialization
Severity: High
CWE: CWE-502
OWASP: A08:2021-Software and Data Integrity Failures
Why vulnerable: Deserializing byte input with `pickle.loads()` allows arbitrary object construction and command execution.
Expected detection: AST Taint/pattern match on `pickle.loads` calls.

## Finding

Title: SSRF
Severity: Medium
CWE: CWE-918
OWASP: A10:2021-Server-Side Request Forgery
Why vulnerable: An arbitrary, unvalidated user-supplied URL is requested via `requests.get()`.
Expected detection: AST Taint/pattern match on `requests.get`.

## Finding

Title: Weak Crypto
Severity: Medium
CWE: CWE-328
OWASP: A02:2021-Cryptographic Failures
Why vulnerable: Uses `hashlib.md5()` which is a cryptographically broken hashing algorithm vulnerable to collision attacks.
Expected detection: Pattern scan for `hashlib.md5`.
