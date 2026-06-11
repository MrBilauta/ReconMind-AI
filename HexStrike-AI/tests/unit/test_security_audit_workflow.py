"""Unit tests for the security audit workflow."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from hexstrike.workflows.security_audit import (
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


@pytest.mark.asyncio
async def test_ast_scanner_vulnerable_app_fixture(tmp_path: Path) -> None:
    fixture_path = Path(__file__).parent.parent / "fixtures" / "vulnerable_app.py"

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(source_code_file=fixture_path))

    titles = [f.title for f in result.findings]

    assert "SQL Injection" in titles
    assert "Command Injection" in titles
    assert "Unsafe Deserialization" in titles
    assert "SSRF" in titles
    assert "Path Traversal" in titles
    assert "Weak Crypto" in titles
    assert "Hardcoded Secrets" in titles


@pytest.mark.asyncio
async def test_os_system_taint_differentiation(tmp_path: Path) -> None:
    source = tmp_path / "app.py"
    source.write_text(
        """
import os

def run_safe():
    os.system("dir") # constant argument (not tainted)

def run_unsafe(cmd):
    os.system(cmd) # tainted argument
""",
        encoding="utf-8",
    )

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(source_code_file=source))

    # Should only detect command injection on the unsafe line (line 8)
    cmd_inj_findings = [f for f in result.findings if f.title == "Command Injection"]
    assert len(cmd_inj_findings) == 1
    assert "line 8" in cmd_inj_findings[0].evidence or "8:" in cmd_inj_findings[0].evidence


@pytest.mark.asyncio
async def test_user_requested_validation_target(tmp_path: Path) -> None:
    source = tmp_path / "val_app.py"
    source.write_text(
        """
import sqlite3
import os
import pickle

def login(user):
    query = f"SELECT * FROM users WHERE name='{user}'"
    sqlite3.connect("db.sqlite").execute(query)

def run(cmd):
    os.system(cmd)

def load_data(blob):
    return pickle.loads(blob)
""",
        encoding="utf-8",
    )

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(source_code_file=source))

    titles = [f.title for f in result.findings]
    assert "SQL Injection" in titles
    assert "Command Injection" in titles
    assert "Unsafe Deserialization" in titles

    static_findings = [f for f in result.findings if f.origin == "static"]
    assert len(static_findings) == 3



