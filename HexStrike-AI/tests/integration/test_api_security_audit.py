"""Integration tests for the security audit API endpoint."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from hexstrike.api.app import create_app


def test_security_audit_endpoint_returns_report(tmp_path: Path, monkeypatch) -> None:
    source = tmp_path / "sample.py"
    source.write_text(
        """
import os

def run(value):
    return eval(value)
""",
        encoding="utf-8",
    )

    from hexstrike.workflows import security_audit as workflow_mod

    class FakeWorkflow:
        def __init__(self, *args, **kwargs) -> None:
            self.args = args
            self.kwargs = kwargs

        async def run(self, request):
            return workflow_mod.SecurityAuditReport(
                executive_summary="summary",
                findings=[
                    workflow_mod.SecurityAuditFinding(
                        title="Dynamic code execution via eval",
                        severity="Critical",
                        description="The code evaluates dynamic content.",
                        impact="Arbitrary code execution.",
                        evidence=f"{source}:4: return eval(value)",
                        remediation="Remove eval().",
                        source_file=str(source),
                        language="python",
                    )
                ],
                risk_score=40,
                report_path=tmp_path / "report.md",
                report_markdown="# Executive Summary\nsummary\n",
                analyzed_files=[str(source)],
                languages=["python"],
                code_agent_notes="[]",
            )

    monkeypatch.setattr(workflow_mod, "SecurityAuditWorkflow", FakeWorkflow)

    with TestClient(create_app()) as client:
        response = client.post(
            "/api/v1/security-audit/",
            json={"source_code_file": str(source)},
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["risk_score"] == 40
        assert body["findings"][0]["severity"] == "Critical"
        assert body["report_markdown"].startswith("# Executive Summary")
