"""Unit tests for Phase 3 AI-Assisted Security Analysis."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from hexstrike.api.app import create_app
from hexstrike.cli import app as cli_app
from hexstrike.workflows.security_audit import (
    SecurityAuditRequest,
    SecurityAuditWorkflow,
    explain_vulnerability,
    generate_fixed_code,
    generate_secure_patch,
)

runner = CliRunner()


@pytest.mark.asyncio
async def test_explain_vulnerability_mock() -> None:
    res = await explain_vulnerability(
        vulnerability_type="Command Injection",
        source_code="os.system(user_input)",
        router=None,
    )
    assert res["cwe"] == "CWE-78"
    assert "system commands" in res["explanation"].lower()
    assert "subprocess" in res["alternative"].lower()


@pytest.mark.asyncio
async def test_generate_fixed_code_mock() -> None:
    fixed = await generate_fixed_code(
        vulnerability_type="Command Injection",
        source_code="os.system(user_input)",
        router=None,
    )
    assert "subprocess" in fixed
    assert "shell=False" in fixed


def test_generate_secure_patch() -> None:
    original = "def run(cmd):\n    os.system(cmd)\n"
    fixed = "def run(cmd):\n    import subprocess\n    subprocess.run([cmd], shell=False)\n"
    patch = generate_secure_patch(original, fixed, "app.py")
    assert "--- a/app.py" in patch
    assert "+++ b/app.py" in patch
    assert "-    os.system(cmd)" in patch
    assert "+    subprocess.run([cmd], shell=False)" in patch


def test_explain_vulnerability_api() -> None:
    app = create_app()
    with TestClient(app) as client:
        payload = {
            "vulnerability_type": "SQL Injection",
            "source_code": "query = f'SELECT * FROM users WHERE name={user}'",
        }
        response = client.post("/api/v1/explain-vulnerability", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["cwe"] == "CWE-89"
        assert "parameterized" in data["alternative"].lower()


def test_generate_fix_api() -> None:
    app = create_app()
    with TestClient(app) as client:
        payload = {
            "vulnerability_type": "Command Injection",
            "source_code": "def run(cmd):\n    os.system(cmd)",
        }
        response = client.post("/api/v1/generate-fix", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "subprocess" in data["fixed_code"]


def test_generate_patch_api() -> None:
    app = create_app()
    with TestClient(app) as client:
        payload = {
            "vulnerability_type": "Command Injection",
            "source_code": "def run(cmd):\n    os.system(cmd)",
        }
        response = client.post("/api/v1/generate-patch", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "--- a/app.py" in data["patch"]
        assert "+    import subprocess" in data["patch"]


def test_cli_explain_vulnerability(tmp_path: Path) -> None:
    code_file = tmp_path / "app.py"
    code_file.write_text("def run(cmd):\n    os.system(cmd)\n", encoding="utf-8")

    result = runner.invoke(
        cli_app,
        ["explain-vulnerability", "--type", "Command Injection", "--file", str(code_file)],
    )
    assert result.exit_code == 0
    assert "CWE-78" in result.output
    assert "vulnerability" in result.output.lower()
    assert "commands" in result.output.lower()



def test_cli_generate_fix(tmp_path: Path) -> None:
    code_file = tmp_path / "app.py"
    code_file.write_text("def run(cmd):\n    os.system(cmd)\n", encoding="utf-8")

    result = runner.invoke(
        cli_app,
        ["generate-fix", "--type", "Command Injection", "--file", str(code_file)],
    )
    assert result.exit_code == 0
    assert "subprocess" in result.output


def test_cli_generate_patch(tmp_path: Path) -> None:
    code_file = tmp_path / "app.py"
    code_file.write_text("def run(cmd):\n    os.system(cmd)\n", encoding="utf-8")

    result = runner.invoke(
        cli_app,
        ["generate-patch", "--type", "Command Injection", "--file", str(code_file)],
    )
    assert result.exit_code == 0
    assert "--- a/app.py" in result.output
    assert "-    os.system(cmd)" in result.output


class FakeCodeAgent:
    async def run(self, agent_input, context):
        from hexstrike.agents.base import AgentOutput, AgentResult
        result = AgentOutput(success=True, result="[]")
        return AgentResult(output=result, duration_ms=1.0)


@pytest.mark.asyncio
async def test_end_to_end_pipeline_validation(tmp_path: Path) -> None:
    # Validation Target: Input file containing os.system(user_input)
    source = tmp_path / "vuln_cmd.py"
    source.write_text(
        """
def execute_cmd(user_input):
    os.system(user_input)
""",
        encoding="utf-8",
    )

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(source_code_file=source))

    # 1. Detection
    cmd_findings = [f for f in result.findings if f.title == "Command Injection"]
    assert len(cmd_findings) == 1
    finding = cmd_findings[0]

    # 2. AI Explanation and Remediation
    assert finding.ai_analysis is not None
    assert "system commands" in finding.ai_analysis.lower()
    assert finding.secure_alternative is not None
    assert "subprocess" in finding.secure_alternative.lower()

    # 3. Secure Code Example
    assert finding.suggested_fix is not None
    assert "subprocess" in finding.suggested_fix

    # 4. Patch Diff
    assert finding.generated_patch is not None
    assert "--- a/vuln_cmd.py" in finding.generated_patch
    assert "-    os.system(user_input)" in finding.generated_patch
    assert "+    import subprocess" in finding.generated_patch
