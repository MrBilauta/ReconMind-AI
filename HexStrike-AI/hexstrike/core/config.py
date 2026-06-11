"""Application configuration via environment variables and YAML files."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from env vars and .env files."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "hexstrike-ai"
    environment: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    # LLM Providers
    default_llm_provider: str = "nvidia"
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    nvidia_api_key: str | None = None
    nvidia_base_url: str = "https://integrate.api.nvidia.com/v1"
    providers_config_path: Path = Path(__file__).resolve().parents[2] / "configs" / "app.yaml"
    llm_timeout_seconds: int = 60
    llm_max_retries: int = 3

    # MCP Servers
    mcp_servers_config_path: Path = Path("configs/mcp_servers.yaml")
    mcp_discovery_enabled: bool = True
    mcp_request_timeout: int = 30

    # Tools
    tools_sandbox_enabled: bool = True
    tools_max_concurrent: int = 32

    # Storage
    data_dir: Path = Path("data")
    logs_dir: Path = Path("logs")
    reports_dir: Path = Path("reports/outputs")
    prompts_dir: Path = Path("prompts/templates")
    database_url: str = Field(default="sqlite:///hexstrike.db")

    # Observability
    enable_tracing: bool = False
    enable_metrics: bool = True
    otlp_endpoint: str | None = None

    # Security
    secret_key: str = "change-me-in-production"
    rate_limit_per_minute: int = 120

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @property
    def is_development(self) -> bool:
        return self.environment == "development"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
