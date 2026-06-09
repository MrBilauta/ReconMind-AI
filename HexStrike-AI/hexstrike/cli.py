"""Command-line interface for HexStrike AI."""

from __future__ import annotations

import asyncio

import typer
import uvicorn
from rich.console import Console

from hexstrike import __version__
from hexstrike.agents.registry import AgentRegistry
from hexstrike.core.config import get_settings
from hexstrike.core.logging import configure_logging
from hexstrike.mcp_servers.registry import MCPRegistry
from hexstrike.tools.registry import ToolRegistry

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
    import IPython

    IPython.start_ipython(argv=[])


def cli_entry() -> None:  # pragma: no cover
    app()


if __name__ == "__main__":  # pragma: no cover
    cli_entry()
