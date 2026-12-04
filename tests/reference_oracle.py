"""Independent analytical arithmetic for the frozen reference dataset."""

import ast
import math
import operator
from collections.abc import Callable
from fractions import Fraction

Number = Fraction | float

_BINARY: dict[type[ast.operator], Callable[[Number, Number], Number]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}


def _integer(number: Number) -> int:
    if not isinstance(number, Fraction) or number.denominator != 1:
        raise ValueError("Expected an exact integer")
    return number.numerator


def _function(name: str, args: list[Number]) -> Number:
    if name == "choose":
        n, k = map(_integer, args)
        return Fraction(math.comb(n, k))
    if name == "factorial":
        return Fraction(math.factorial(_integer(args[0])))
    if name == "exp":
        return math.exp(args[0])
    if name == "sqrt":
        value = args[0]
        if isinstance(value, Fraction):
            top, bottom = math.isqrt(value.numerator), math.isqrt(value.denominator)
            if top**2 == value.numerator and bottom**2 == value.denominator:
                return Fraction(top, bottom)
        return math.sqrt(value)
    if name == "cdf":
        return math.erfc(-float(args[0]) / math.sqrt(2)) / 2
    if name == "sf":
        return math.erfc(float(args[0]) / math.sqrt(2)) / 2
    raise ValueError(f"Unknown oracle operation {name}")


def _calculate(node: ast.expr) -> Number:
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return Fraction(node.value)
    if isinstance(node, ast.Name) and node.id == "pi":
        return math.pi
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_calculate(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        left, right = _calculate(node.left), _calculate(node.right)
        if isinstance(node.op, ast.Pow):
            return left ** _integer(right)
        return _BINARY[type(node.op)](left, right)
    if (
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and not node.keywords
    ):
        return _function(node.func.id, [_calculate(arg) for arg in node.args])
    raise ValueError("Unsupported oracle expression")


def analytical_value(expression: str) -> Number:
    """Interpret a small arithmetic notation; all other syntax is rejected."""
    return _calculate(ast.parse(expression, mode="eval").body)
