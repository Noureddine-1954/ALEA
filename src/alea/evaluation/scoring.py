"""Deterministic result comparison and descriptive statistics."""

import math
import re
import unicodedata
from fractions import Fraction
from typing import Literal

from alea.settings import MathSettings

ExpectedStatus = Literal["solved", "needs_clarification", "unsupported"]


def number(value: object) -> Fraction:
    if type(value) is int:
        return Fraction(value)
    if isinstance(value, dict) and set(value) == {"numerator", "denominator"}:
        numerator, denominator = value["numerator"], value["denominator"]
        if type(numerator) is int and type(denominator) is int and denominator > 0:
            return Fraction(numerator, denominator)
    if (
        isinstance(value, str)
        and len(value) <= 256
        and re.fullmatch(
            r"[+-]?(?:[0-9]+/[1-9][0-9]*|(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)"
            r"(?:[eE][+-]?[0-9]{1,3})?)",
            value.strip(),
        )
    ):
        return Fraction(value)
    raise ValueError("Expected an exact integer, ratio or decimal")


def compare(
    value: object, expected: object, approximate: bool, limits: MathSettings
) -> bool:
    if type(expected) is bool:
        return value is expected
    try:
        if approximate:
            actual = value if type(value) is float else float(number(value))
            target = (
                float(expected) if type(expected) is float else float(number(expected))
            )
            return math.isclose(
                actual,
                target,
                rel_tol=limits.float_rel_tol,
                abs_tol=limits.float_abs_tol,
            )
        return number(value) == number(expected)
    except (ValueError, OverflowError, ZeroDivisionError):
        return False


def _normalized(text: str) -> str:
    return " ".join(
        re.findall(
            r"[^\W_]+",
            "".join(
                c
                for c in unicodedata.normalize("NFKD", text.casefold())
                if not unicodedata.combining(c)
            ),
        )
    )


def clarification_matches(message: str, criteria: tuple[tuple[str, ...], ...]) -> bool:
    text = f" {_normalized(message)} "
    return bool(criteria) and all(
        any(f" {_normalized(alias)} " in text for alias in group) for group in criteria
    )


def ratio(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def wilson(successes: int, total: int) -> tuple[float, float] | None:
    if not total:
        return None
    z = 1.959963984540054
    p = successes / total
    offset = z**2 / total
    center = (p + offset / 2) / (1 + offset)
    half = z * math.sqrt(p * (1 - p) / total + offset / (4 * total)) / (1 + offset)
    return max(0.0, center - half), min(1.0, center + half)
