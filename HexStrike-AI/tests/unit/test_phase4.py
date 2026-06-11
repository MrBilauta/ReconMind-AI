"""Unit tests for Phase 4: Production Validation & Real-World Security Analysis."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from hexstrike.cli import app as cli_app
from hexstrike.workflows.security_audit import (
    SecurityAuditRequest,
    SecurityAuditWorkflow,
    validate_ai_patch,
)

runner = CliRunner()


class FakeCodeAgent:
    async def run(self, agent_input, context):
        from hexstrike.agents.base import AgentOutput, AgentResult
        result = AgentOutput(success=True, result="[]")
        return AgentResult(output=result, duration_ms=1.0)


@pytest.mark.asyncio
async def test_multi_language_pattern_detection(tmp_path: Path) -> None:
    # 1. JavaScript Target
    js_file = tmp_path / "app.js"
    js_file.write_text(
        """
        const { exec } = require('child_process');
        const db = require('./db');
        const fs = require('fs');
        const axios = require('axios');

        // Command Injection
        exec(userInput);

        // SQL Injection
        db.query(`SELECT * FROM users WHERE id = ${req.query.id}`);

        // Path Traversal
        fs.readFile(req.query.path);

        // SSRF
        axios.get(req.query.url);

        // Weak Crypto
        const hash = crypto.createHash('md5');
        """,
        encoding="utf-8"
    )

    # 2. PHP Target
    php_file = tmp_path / "app.php"
    php_file.write_text(
        """
        <?php
        // Command Injection
        shell_exec($_GET['cmd']);

        // SQL Injection
        $db->query("SELECT * FROM users WHERE name = " . $_GET['name']);

        // Path Traversal
        file_get_contents($_GET['file']);

        // SSRF
        curl_exec($ch);

        // Weak Crypto
        md5("data");
        ?>
        """,
        encoding="utf-8"
    )

    # 3. Go Target
    go_file = tmp_path / "app.go"
    go_file.write_text(
        """
        package main
        import (
            "os/exec"
            "os"
            "net/http"
            "crypto/md5"
        )
        func main() {
            // Command Injection
            exec.Command("ping", userInput)

            // SQL Injection
            db.Query(fmt.Sprintf("SELECT * FROM users WHERE id=%s", id))

            // Path Traversal
            os.Open(userInput)

            // SSRF
            http.Get(userInput)

            // Weak Crypto
            md5.New()
        }
        """,
        encoding="utf-8"
    )

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())

    # Scan JavaScript
    result_js = await workflow.run(SecurityAuditRequest(source_code_file=js_file))
    js_titles = [f.title for f in result_js.findings]
    assert "Command Injection" in js_titles
    assert "SQL Injection" in js_titles
    assert "Path Traversal" in js_titles
    assert "SSRF" in js_titles
    assert "Weak Crypto" in js_titles

    # Scan PHP
    result_php = await workflow.run(SecurityAuditRequest(source_code_file=php_file))
    php_titles = [f.title for f in result_php.findings]
    assert "Command Injection" in php_titles
    assert "SQL Injection" in php_titles
    assert "Path Traversal" in php_titles
    assert "SSRF" in php_titles
    assert "Weak Crypto" in php_titles

    # Scan Go
    result_go = await workflow.run(SecurityAuditRequest(source_code_file=go_file))
    go_titles = [f.title for f in result_go.findings]
    assert "Command Injection" in go_titles
    assert "SQL Injection" in go_titles
    assert "Path Traversal" in go_titles
    assert "SSRF" in go_titles
    assert "Weak Crypto" in go_titles


@pytest.mark.asyncio
async def test_concurrency_and_performance_benchmarks(tmp_path: Path) -> None:
    # Create multiple target files to test parallel scanning
    for i in range(5):
        (tmp_path / f"test_{i}.js").write_text("eval(x);", encoding="utf-8")

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(directory=tmp_path))

    # SARIF should exist
    sarif_file = Path(result.report_path).with_suffix(".sarif")
    assert sarif_file.exists()

    # Performance benchmarks and fix rates should be logged in HTML
    html_file = Path(result.report_path).with_suffix(".html")
    assert html_file.exists()
    html_content = html_file.read_text(encoding="utf-8")
    assert "Performance Benchmark" in html_content
    assert "Scan Time:" in html_content
    assert "Memory Growth:" in html_content
    assert "Patch Success Rate" in html_content


def test_ai_patch_validation_logic() -> None:
    # 1. Clean code -> should pass
    clean_py = "def add(x, y):\n    return x + y\n"
    assert validate_ai_patch("python", clean_py, "Command Injection") is True

    # 2. Syntax error -> should fail
    syntax_error_py = "def add(x, y)\n    return x + y\n"
    assert validate_ai_patch("python", syntax_error_py, "Command Injection") is False

    # 3. Code containing a vulnerability of same type -> should fail
    vulnerable_py = "import os\ndef run(cmd):\n    os.system(cmd)\n"
    assert validate_ai_patch("python", vulnerable_py, "Command Injection") is False

    # 4. Code containing high severity vulnerability -> should fail
    vulnerable_eval = "def run(x):\n    eval(x)\n"
    assert validate_ai_patch("python", vulnerable_eval, "SQL Injection") is False


@pytest.mark.asyncio
async def test_sarif_export_format(tmp_path: Path) -> None:
    vuln_file = tmp_path / "app.py"
    vuln_file.write_text("eval(x);", encoding="utf-8")

    workflow = SecurityAuditWorkflow(router=None, reports_dir=tmp_path / "reports", code_agent=FakeCodeAgent())
    result = await workflow.run(SecurityAuditRequest(source_code_file=vuln_file))

    sarif_file = Path(result.report_path).with_suffix(".sarif")
    assert sarif_file.exists()

    sarif_data = json.loads(sarif_file.read_text(encoding="utf-8"))
    assert sarif_data["version"] == "2.1.0"
    assert len(sarif_data["runs"]) > 0
    run = sarif_data["runs"][0]
    assert run["tool"]["driver"]["name"] == "HexStrike-AI"
    assert len(run["results"]) > 0
    # Rule should match eval (CWE-95)
    assert run["results"][0]["ruleId"] == "CWE-95"


def test_cli_security_gate_fail_on(tmp_path: Path) -> None:
    vuln_file = tmp_path / "app.py"
    vuln_file.write_text("import os\nos.system(x)\n", encoding="utf-8")

    # Command Injection (High/Critical) is present.
    # Invoking CLI with --fail-on High should fail (exit_code=1)
    result = runner.invoke(
        cli_app,
        ["security-audit", "--file", str(vuln_file), "--output-name", "gate-test-1", "--fail-on", "High"],
    )
    assert result.exit_code == 1
    assert "Security Gate Failed" in result.output

    # Invoking CLI with --fail-on None should pass (exit_code=0)
    result_none = runner.invoke(
        cli_app,
        ["security-audit", "--file", str(vuln_file), "--output-name", "gate-test-2", "--fail-on", "None"],
    )
    assert result_none.exit_code == 0
