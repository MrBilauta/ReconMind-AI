"""Centralized exception hierarchy for HexStrike AI."""


class HexStrikeError(Exception):
    """Base exception for all HexStrike errors."""


class ConfigError(HexStrikeError):
    """Configuration is invalid or missing."""


class AgentError(HexStrikeError):
    """Agent failed to execute or produce valid output."""


class ToolError(HexStrikeError):
    """Tool execution failed or returned invalid output."""


class MCPServerError(HexStrikeError):
    """MCP server connection or protocol error."""


class PromptError(HexStrikeError):
    """Prompt template rendering or validation error."""


class RateLimitError(HexStrikeError):
    """Rate limit exceeded."""
