"""Shared domains and resource bounds for direct and registered tool calls."""

from collections.abc import Sequence
from fractions import Fraction

from alea.settings import MathSettings

DEFAULT_LIMITS = MathSettings()
Exact = int | Fraction


class MathLimitError(ValueError):
    """A valid computation exceeds the configured or representable range."""


def check_count(value: int, limits: MathSettings) -> None:
    if type(value) is not int:
        raise TypeError("Counts must be integers")
    if value < 0:
        raise ValueError("Counts must be nonnegative")
    if value > limits.max_count_input:
        raise MathLimitError("Count exceeds math.max_count_input")


def check_size(values: Sequence[object], limits: MathSettings) -> None:
    if not isinstance(values, Sequence) or isinstance(values, (str, bytes, bytearray)):
        raise TypeError("Expected a finite sequence")
    try:
        size = len(values)
    except OverflowError as error:
        raise MathLimitError("Sequence exceeds math.max_enumerated_outcomes") from error
    if size > limits.max_enumerated_outcomes:
        raise MathLimitError("Sequence exceeds math.max_enumerated_outcomes")


def rational(value: Exact, limits: MathSettings) -> Fraction:
    if type(value) not in (int, Fraction):
        raise TypeError("Expected an integer or an exact Fraction")
    if max(value.numerator.bit_length(), value.denominator.bit_length()) > (
        limits.max_rational_bits
    ):
        raise MathLimitError("Rational exceeds math.max_rational_bits")
    return Fraction(value)


def probability(value: Exact, limits: MathSettings) -> Fraction:
    result = rational(value, limits)
    if not 0 <= result <= 1:
        raise ValueError("Probability must lie in [0, 1]")
    return result


def check_integer(value: int, limits: MathSettings) -> None:
    """Bound a signed integer, including a point outside a discrete support."""
    if type(value) is not int:
        raise TypeError("Expected an integer")
    check_count(abs(value), limits)


def ordered_bounds(
    lower: Exact, upper: Exact, limits: MathSettings
) -> tuple[Fraction, Fraction]:
    low, high = rational(lower, limits), rational(upper, limits)
    if low > high:
        raise ValueError("Require lower <= upper")
    return low, high


def bounded_power(base: Fraction, exponent: int, limits: MathSettings) -> Fraction:
    """Compute a power with bounded intermediates and exact reduced results."""
    result = Fraction(1)
    while exponent:
        if exponent & 1:
            result = rational(result * base, limits)
        exponent >>= 1
        if exponent:
            base = rational(base * base, limits)
    return result
