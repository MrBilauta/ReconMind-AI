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
from hexstrike.mcp_servers.registry import MCPRegistry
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

    asyncio.run(_run())


def cli_entry() -> None:  # pragma: no cover
    app()


if __name__ == "__main__":  # pragma: no cover
    cli_entry()
