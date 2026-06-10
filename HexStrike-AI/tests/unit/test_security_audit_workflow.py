"""Unit tests for the security audit workflow."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from hexstrike.workflows.security_audit import (
    SecurityAuditFinding,
    SecurityAuditRequest,
    SecurityAuditWorkflow,
)


class FakeCodeAgent:
    async def run(self, agent_input, context):
        from hexstrike.agents.base import AgentOutput, AgentResult

        payload = json.dumps(
            [
                {
                    "title": "Missing input validation",
                    "severity": "High",
                    "description": "The function trusts inputs.",
                    "impact": "Untrusted input may be processed.",
                    "evidence": "workflow note",
                    "remediation": "Validate inputs.",
                }
            ]
        )
        result = AgentOutput(
            success=True,
            result=payload,
        )
        return AgentResult(output=result, duration_ms=1.0)


@pytest.mark.asyncio
async def test_security_audit_workflow_scans_file_and_saves_report(tmp_path: Path) -> None:
    source = tmp_path / "sample.py"
    source.write_text(
        """
import subprocess

def unsafe(command):
    return eval(command)
""",
        encoding="utf-8",
    )

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(source_code_file=source))

    assert result.report_path.exists()
    assert "# Executive Summary" in result.report_markdown
    assert "# Findings" in result.report_markdown
    assert any(finding.severity == "Critical" for finding in result.findings)
    assert any(finding.severity == "High" for finding in result.findings)


@pytest.mark.asyncio
async def test_security_audit_workflow_scans_directory(tmp_path: Path) -> None:
    source_dir = tmp_path / "src"
    source_dir.mkdir()
    (source_dir / "main.py").write_text("def run(x):\n    return eval(x)\n", encoding="utf-8")

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(directory=source_dir))

    assert str(source_dir / "main.py") in result.analyzed_files


@pytest.mark.asyncio
async def test_security_audit_workflow_scans_git_repository(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "bad.py").write_text("def run(x):\n    return eval(x)\n", encoding="utf-8")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "add", "bad.py"], cwd=repo, check=True, capture_output=True)

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(git_repository=repo))

    assert str(repo / "bad.py") in result.analyzed_files
