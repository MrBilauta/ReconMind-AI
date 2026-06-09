# Contributing to HexStrike AI

Thanks for your interest in contributing! Please read the following before opening an issue or PR.

## Development setup

```bash
git clone https://github.com/your-org/hexstrike-ai.git
cd hexstrike-ai
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pre-commit install
```

## Pull requests

1. Fork the repo and create a feature branch.
2. Make focused commits with clear messages.
3. Add or update tests for behavioral changes.
4. Ensure `ruff`, `mypy`, and `pytest` all pass.
5. Open a PR using the provided template.

## Code style

- Python 3.11+ with full type hints.
- Formatter: `black` (line length 100), linter: `ruff`.
- Docstrings: Google style.
- Commits: Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, ...).

## Reporting bugs

Use the **Bug report** issue template and include reproduction steps, environment, and logs.
