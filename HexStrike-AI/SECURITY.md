# Security Policy

## Supported versions

| Version | Supported          |
|---------|--------------------|
| 1.0.x   | :white_check_mark: |
| 0.1.x   | :white_check_mark: |

## Reporting a vulnerability

Please **do not** open a public GitHub issue for security problems. Instead, email
**security@hexstrike.example.com** (replace with your real address) with a
detailed description and reproduction steps. We aim to acknowledge reports
within 2 business days.

## Best practices for this codebase

- Never commit secrets. Use `.env` (gitignored) and your secret manager.
- Keep `SECRET_KEY` strong and rotated.
- Restrict `CORS_ORIGINS` to known frontends in production.
- Run containers as a non-root user (the provided image already does).
- Mount `data/`, `logs/`, and `reports/` on encrypted, backed-up storage.
