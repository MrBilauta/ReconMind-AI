"""Tests for the security audit CLI command."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from hexstrike.cli import app


def test_security_audit_cli_runs_and_prints_saved_path(tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "sample.py"
    source.write_text("def run(x):\n    return eval(x)\n", encoding="utf-8")

    from hexstrike import cli as cli_mod

    class FakeWorkflow:
        def __init__(self, *args, **kwargs) -> None:
            self.args = args
            self.kwargs = kwargs

        async def run(self, request):
            class Result:
                report_markdown = "# Executive Summary\nsummary\n"
                report_path = tmp_path / "report.md"

            Result.report_path.write_text(Result.report_markdown, encoding="utf-8")
            return Result()

    monkeypatch.setattr(cli_mod, "SecurityAuditWorkflow", FakeWorkflow)

    runner = CliRunner()
    result = runner.invoke(app, ["security-audit", "--file", str(source), "--output-name", "audit.md"])

    assert result.exit_code == 0, result.output
    assert "# Executive Summary" in result.output
    assert "Saved report:" in result.output
