"""Safe calculator tool using AST evaluation."""

from __future__ import annotations

import ast
import operator
from typing import Any

from hexstrike.tools.base import Tool, ToolContext, ToolResult
from hexstrike.tools.registry import ToolRegistry

_BIN_OPS: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}


class CalcError(ValueError):
    pass


def _safe_eval(expr: str) -> float | int:
    tree = ast.parse(expr, mode="eval")

    def _eval(node: ast.AST) -> float | int:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            return _BIN_OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -_eval(node.operand)
        raise CalcError(f"Unsupported expression: {ast.dump(node)}")

    return _eval(tree)


@ToolRegistry.register("calculator")
class CalculatorTool(Tool):
    """Safely evaluate arithmetic expressions."""

    name = "calculator"
    description = "Evaluate a basic arithmetic expression and return the result."

    async def execute(self, params: dict[str, Any], context: ToolContext) -> ToolResult:
        expression = str(params.get("expression", ""))
        try:
            value = _safe_eval(expression)
            return ToolResult(success=True, output={"value": value, "expression": expression})
        except CalcError as exc:
            return ToolResult(success=False, error=str(exc))
        except SyntaxError as exc:
            return ToolResult(success=False, error=f"Invalid syntax: {exc}")
