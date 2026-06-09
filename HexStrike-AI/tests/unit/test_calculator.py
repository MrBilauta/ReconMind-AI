"""Tests for the calculator tool."""

from __future__ import annotations

import pytest

from hexstrike.tools.base import ToolContext
from hexstrike.tools.calculator_tool import CalculatorTool


@pytest.mark.asyncio
async def test_calculator_basic_arithmetic() -> None:
    tool = CalculatorTool()
    result = await tool.execute({"expression": "2 + 3 * 4"}, ToolContext())
    assert result.success
    assert result.output["value"] == 14


@pytest.mark.asyncio
async def test_calculator_rejects_unsupported_expression() -> None:
    tool = CalculatorTool()
    result = await tool.execute({"expression": "__import__('os').system('echo pwn')"}, ToolContext())
    assert not result.success
    assert result.error
