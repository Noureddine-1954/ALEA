"""Exact finite probabilities and moments of a discrete distribution."""

import math
from collections.abc import Sequence
from fractions import Fraction

from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    MathLimitError,
    check_count,
    check_size,
    probability,
    rational,
)
from alea.settings import MathSettings

Distribution = Sequence[tuple[Exact, Exact]]


def uniform_probability(
    favorable: int, total: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Divide event cardinality by the size of a finite equiprobable universe."""
    check_count(favorable, limits)
    check_count(total, limits)
    if total == 0 or favorable > total:
        raise ValueError("Require a nonempty universe and favorable <= total")
    return rational(Fraction(favorable, total), limits)


def complement_probability(
    p: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the mass outside an event of probability p."""
    return 1 - probability(p, limits)


def _distribution(
    distribution: Distribution, limits: MathSettings
) -> dict[Fraction, Fraction]:
    check_size(distribution, limits)
    masses: dict[Fraction, Fraction] = {}
    total = Fraction(0)
    for pair in distribution:
        if not isinstance(pair, tuple) or len(pair) != 2:
            raise TypeError("Each row must be an (outcome, probability) tuple")
        outcome = rational(pair[0], limits)
        mass = probability(pair[1], limits)
        if outcome in masses:
            raise ValueError("Outcomes in a probability distribution must be distinct")
        masses[outcome] = mass
        total = rational(total + mass, limits)
    if total != 1:
        raise ValueError("Probability masses must sum to one")
    return masses


def _mean(masses: dict[Fraction, Fraction], limits: MathSettings) -> Fraction:
    mean = Fraction(0)
    for outcome, mass in masses.items():
        mean = rational(mean + outcome * mass, limits)
    return mean


def expectation(
    distribution: Distribution, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the probability-weighted sum of all possible values."""
    return _mean(_distribution(distribution, limits), limits)


def variance(
    distribution: Distribution, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the population mean squared deviation from the exact expectation."""
    masses = _distribution(distribution, limits)
    mean = _mean(masses, limits)
    result = Fraction(0)
    for outcome, mass in masses.items():
        result = rational(result + mass * (outcome - mean) ** 2, limits)
    return result


def standard_deviation(
    distribution: Distribution, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction | float:
    """Take the exact rational square root when possible, else approximate it."""
    var = variance(distribution, limits=limits)
    a, b = var.as_integer_ratio()
    root_a, root_b = math.isqrt(a), math.isqrt(b)
    if root_a**2 == a and root_b**2 == b:
        return Fraction(root_a, root_b)

    # Scaling by an even power of two keeps the radicand near one, even when
    # the variance itself is outside float range but its square root fits.
    exponent = (a.bit_length() - b.bit_length()) // 2
    scaled = Fraction(a << max(0, -2 * exponent), b << max(0, 2 * exponent))
    try:
        result = math.ldexp(math.sqrt(float(scaled)), exponent)
    except OverflowError as error:
        raise MathLimitError("Standard deviation exceeds float range") from error
    if result == 0:
        raise MathLimitError("Standard deviation underflows float range")
    return result
