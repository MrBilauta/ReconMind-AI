# Vulnerabilities

## Finding

Title: Hardcoded Secrets
Severity: High
CWE: CWE-798
OWASP: A07:2021-Identification and Authentication Failures
Why vulnerable: Storing AWS credential constants leaks credentials to anyone with code visibility.
Expected detection: Pattern match scanning on AWS key assignment regex.

## Finding

Title: Command Injection
Severity: Critical
CWE: CWE-78
OWASP: A03:2021-Injection
Why vulnerable: Concatenates user-controlled string straight into `shell_exec` command.
Expected detection: Pattern scanning match on `shell_exec` calls.

## Finding

Title: SQL Injection
Severity: High
CWE: CWE-89
OWASP: A03:2021-Injection
Why vulnerable: Dynamic string concatenation directly executes unsanitized user query structures.
Expected detection: Pattern scanning match on `mysqli_query` or `$db->query` containing concats.

## Finding

Title: Path Traversal
Severity: High
CWE: CWE-22
OWASP: A01:2021-Broken Access Control
Why vulnerable: Dynamic relative filesystem resolution via `file_get_contents` accepts directory traversal inputs.
Expected detection: Pattern scanning match on `file_get_contents`.

## Finding

Title: SSRF
Severity: Medium
CWE: CWE-918
OWASP: A10:2021-Server-Side Request Forgery
Why vulnerable: Pulls remote responses through cURL loops without protocol constraints.
Expected detection: Pattern scanning match on `curl_exec` calls.

## Finding

Title: Weak Crypto
Severity: Medium
CWE: CWE-328
OWASP: A02:2021-Cryptographic Failures
Why vulnerable: Obsolete MD5 hash usage lacks collision resistance.
Expected detection: Pattern scanning match on `md5()` calls.
