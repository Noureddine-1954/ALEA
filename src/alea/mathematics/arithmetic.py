"""Exact composition operations on rational quantities."""

from collections.abc import Sequence
from fractions import Fraction

from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    bounded_power,
    check_integer,
    check_size,
    rational,
)
from alea.settings import MathSettings


def add(a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> Fraction:
    """Add exact quantities."""
    return rational(rational(a, limits) + rational(b, limits), limits)


def subtract(a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> Fraction:
    """Subtract b from a."""
    return rational(rational(a, limits) - rational(b, limits), limits)


def multiply(a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> Fraction:
    """Multiply exact quantities."""
    return rational(rational(a, limits) * rational(b, limits), limits)


def divide(a: Exact, b: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> Fraction:
    """Divide a by a nonzero rational b."""
    numerator, denominator = rational(a, limits), rational(b, limits)
    if not denominator:
        raise ValueError("Division requires a nonzero denominator")
    return rational(numerator / denominator, limits)


def power(
    base: Exact, exponent: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Raise a rational to an integer power. Zero to the zeroth power is one."""
    check_integer(exponent, limits)
    value = rational(base, limits)
    if exponent < 0:
        value = divide(1, value, limits=limits)
    return bounded_power(value, abs(exponent), limits)


def sum_exact(
    values: Sequence[Exact], *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Sum a finite sequence of exact quantities, including an empty sequence."""
    check_size(values, limits)
    total = Fraction(0)
    for value in values:
        total = add(total, value, limits=limits)
    return total
