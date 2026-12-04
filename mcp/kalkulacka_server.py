"""MCP kalkulačka pro rozdíl cen. Počítá jen aritmetiku, nic nespouští."""

import ast

from fastmcp import FastMCP

mcp = FastMCP("kalkulacka")

_ALLOWED = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Constant,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.UAdd,
    ast.USub,
)


def _eval(node: ast.AST) -> float:
    if not isinstance(node, _ALLOWED):
        raise ValueError("Povolené jsou jen čísla a operace + - * / // % ** a závorky.")
    if isinstance(node, ast.Expression):
        return _eval(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("Povolená jsou jen čísla.")
        return node.value
    if isinstance(node, ast.UnaryOp):
        value = _eval(node.operand)
        if isinstance(node.op, ast.UAdd):
            return +value
        return -value
    left = _eval(node.left)
    right = _eval(node.right)
    if isinstance(node.op, ast.Pow) and abs(right) > 20:
        raise ValueError("Mocnina je omezená na exponent 20.")
    operations = {
        ast.Add: lambda: left + right,
        ast.Sub: lambda: left - right,
        ast.Mult: lambda: left * right,
        ast.Div: lambda: left / right,
        ast.FloorDiv: lambda: left // right,
        ast.Mod: lambda: left % right,
        ast.Pow: lambda: left ** right,
    }
    return operations[type(node.op)]()


@mcp.tool
def spocitej(vyraz: str) -> str:
    """Vyhodnotí aritmetický výraz. Povolené operace: + - * / // % ** a závorky."""
    try:
        tree = ast.parse(vyraz.strip(), mode="eval")
        result = _eval(tree)
    except (SyntaxError, ValueError, ZeroDivisionError, KeyError) as error:
        return f"Výraz nejde spočítat: {error}"
    if isinstance(result, float) and result.is_integer():
        result = int(result)
    return str(result)


if __name__ == "__main__":
    mcp.run(show_banner=False)
