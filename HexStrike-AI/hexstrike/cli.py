"""Command-line interface for HexStrike AI."""

from __future__ import annotations

import asyncio
from pathlib import Path

import typer
import uvicorn
from rich.console import Console

from hexstrike import __version__
from hexstrike.agents.registry import AgentRegistry
from hexstrike.core.config import get_settings
from hexstrike.core.logging import configure_logging
from hexstrike.tools.registry import ToolRegistry
from hexstrike.workflows.security_audit import SecurityAuditRequest, SecurityAuditWorkflow

app = typer.Typer(help="HexStrike AI - production agent framework.")
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"hexstrike-ai {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: bool = typer.Option(
        False, "--version", "-v", callback=_version_callback, is_eager=True
    ),
) -> None:
    """Top-level command group."""


@app.command()
def serve(
    host: str | None = typer.Option(None, "--host", "-h"),
    port: int | None = typer.Option(None, "--port", "-p"),
    reload: bool = typer.Option(False, "--reload", is_flag=True),
) -> None:
    """Run the HTTP API server."""
    settings = get_settings()
    configure_logging(level=settings.log_level, json_output=settings.is_production)
    uvicorn.run(
        "hexstrike.api.app:create_app",
        factory=True,
        host=host or settings.api_host,
        port=port or settings.api_port,
        reload=reload,
    )


@app.command()
def agents() -> None:
    """List registered agents."""
    for name, cls in AgentRegistry.all().items():
        console.print(f"  • [bold]{name}[/bold] -> {cls.__module__}.{cls.__name__}")


@app.command()
def tools() -> None:
    """List registered tools."""
    for name, tool in ToolRegistry.all().items():
        console.print(f"  • [bold]{name}[/bold] -> {tool.description}")


@app.command()
def mcp() -> None:
    """List registered MCP server classes."""
    console.print("[yellow]Note:[/yellow] only class registrations are shown; instances are runtime state.")


@app.command()
def repl() -> None:
    """Drop into an interactive prompt."""
    import importlib

    ipython = importlib.import_module("IPython")
    ipython.start_ipython(argv=[])


@app.command("security-audit")
def security_audit(
    source_code_file: Path | None = typer.Option(None, "--file", exists=True, file_okay=True, dir_okay=False),
    directory: Path | None = typer.Option(None, "--directory", exists=True, file_okay=False, dir_okay=True),
    git_repository: Path | None = typer.Option(None, "--git-repo", exists=True, file_okay=False, dir_okay=True),
    output_name: str | None = typer.Option(None, "--output-name"),
    fail_on: str = typer.Option("None", "--fail-on", help="Severity threshold to fail the build (Critical, High, Medium, Low, None)"),
) -> None:
    """Run the security audit workflow and save a markdown report."""

    async def _run() -> None:
        workflow = SecurityAuditWorkflow()
        result = await workflow.run(
            SecurityAuditRequest(
                source_code_file=source_code_file,
                directory=directory,
                git_repository=git_repository,
                output_name=output_name,
            )
        )
        console.print(result.report_markdown)
        console.print(f"[green]Saved report:[/green] {result.report_path}")

        # Check security gate if requested
        if fail_on.lower() != "none":
            severity_order = ["critical", "high", "medium", "low", "informational"]
            try:
                target_idx = severity_order.index(fail_on.lower())
            except ValueError:
                console.print(f"[red]Invalid --fail-on option: {fail_on}. Supported: Critical, High, Medium, Low, None[/red]")
                raise typer.Exit(code=2)

            triggering_findings = []
            for f in result.findings:
                # Skip summary placeholder
                if f.origin == "summary":
                    continue
                try:
                    f_idx = severity_order.index(f.severity.lower())
                    if f_idx <= target_idx:
                        triggering_findings.append(f)
                except ValueError:
                    pass
            if triggering_findings:
                console.print(f"[red]Security Gate Failed: Found {len(triggering_findings)} finding(s) with severity '{fail_on}' or higher.[/red]")
                for f in triggering_findings:
                    console.print(f"  - [{f.severity}] {f.title}: {f.evidence or f.description}")
                raise typer.Exit(code=1)

    asyncio.run(_run())


@app.command("explain-vulnerability")
def explain_vuln_cmd(
    vulnerability_type: str = typer.Option(..., "--type"),
    file: Path = typer.Option(..., "--file", exists=True, file_okay=True, dir_okay=False),
    line: int | None = typer.Option(None, "--line"),
) -> None:
    """Explain a vulnerability type and provide context details."""
    async def _run() -> None:
        source_code = file.read_text(encoding="utf-8", errors="ignore")
        from hexstrike.workflows.security_audit import _build_router, explain_vulnerability
        router = _build_router()
        res = await explain_vulnerability(
            vulnerability_type=vulnerability_type,
            source_code=source_code,
            line_number=line,
            router=router
        )
        console.print("[bold purple]Vulnerability Explanation:[/bold purple]")
        console.print(res.get("explanation", "N/A"))
        console.print("\n[bold red]Exploitation Scenario:[/bold red]")
        console.print(res.get("exploitation", "N/A"))
        console.print("\n[bold green]Secure Alternative:[/bold green]")
        console.print(res.get("alternative", "N/A"))
        console.print("\n[bold blue]Suggested Fix:[/bold blue]")
        console.print(res.get("fix", "N/A"))
        console.print(f"\n[bold]CWE:[/bold] {res.get('cwe', 'N/A')} | [bold]OWASP:[/bold] {res.get('owasp', 'N/A')} | [bold]CVSS:[/bold] {res.get('cvss_estimate', 'N/A')} ({res.get('cvss_vector', 'N/A')})")

    asyncio.run(_run())


@app.command("generate-fix")
def generate_fix_cmd(
    vulnerability_type: str = typer.Option(..., "--type"),
    file: Path = typer.Option(..., "--file", exists=True, file_okay=True, dir_okay=False),
    line: int | None = typer.Option(None, "--line"),
) -> None:
    """Generate a secure code replacement for a vulnerability."""
    async def _run() -> None:
        source_code = file.read_text(encoding="utf-8", errors="ignore")
        from hexstrike.workflows.security_audit import _build_router, generate_fixed_code
        router = _build_router()
        fixed = await generate_fixed_code(
            vulnerability_type=vulnerability_type,
            source_code=source_code,
            line_number=line,
            router=router
        )
        console.print(fixed)

    asyncio.run(_run())


@app.command("generate-patch")
def generate_patch_cmd(
    vulnerability_type: str = typer.Option(..., "--type"),
    file: Path = typer.Option(..., "--file", exists=True, file_okay=True, dir_okay=False),
    line: int | None = typer.Option(None, "--line"),
) -> None:
    """Generate a unified diff patch to fix a vulnerability."""
    async def _run() -> None:
        source_code = file.read_text(encoding="utf-8", errors="ignore")
        from hexstrike.workflows.security_audit import (
            _build_router,
            generate_fixed_code,
            generate_secure_patch,
        )
        router = _build_router()
        fixed = await generate_fixed_code(
            vulnerability_type=vulnerability_type,
            source_code=source_code,
            line_number=line,
            router=router
        )
        patch = generate_secure_patch(source_code, fixed, file.name)
        console.print(patch)

    asyncio.run(_run())


@app.command("serve-mcp")
def serve_mcp(
    server: str = typer.Option("http://127.0.0.1:8000/flask", "--server", help="HexStrike server API URL"),
    debug: bool = typer.Option(False, "--debug", help="Enable debug logging"),
) -> None:
    """Run the FastMCP client gateway connecting to HexStrike Tools API."""
    import sys
    sys.argv = [sys.argv[0]]
    sys.argv.extend(["--server", server])
    if debug:
        sys.argv.append("--debug")

    from hexstrike.hexstrike_mcp import main as mcp_main
    mcp_main()


def cli_entry() -> None:  # pragma: no cover
    app()


if __name__ == "__main__":  # pragma: no cover
    cli_entry()

