"""Exact finite probabilities and moments of a discrete distribution."""

import math
from collections.abc import Sequence
from fractions import Fraction

from alea.mathematics.arithmetic import sum_exact
from alea.mathematics.finite_space import normalized_masses
from alea.mathematics.tooling import authorized_tool
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    MathLimitError,
    bounded_power,
    check_count,
    check_size,
    ordered_bounds,
    probability,
    rational,
)
from alea.settings import MathSettings

Distribution = Sequence[tuple[Exact, Exact]]
FiniteLaw = tuple[tuple[Fraction, Fraction], ...]


def _aggregate(
    values: Sequence[Fraction], weights: Sequence[Fraction], limits: MathSettings
) -> FiniteLaw:
    masses: dict[Fraction, Fraction] = {}
    for x, p in zip(values, weights, strict=True):
        masses[x] = rational(masses.get(x, Fraction()) + p, limits)
    return tuple(sorted(masses.items()))


@authorized_tool(
    description="Induce the distribution law of a finite random variable.",
    formula="P(X=x) = Σ_{i : values[i]=x} masses[i]",
    applicability="Exact rational value and mass per outcome, aligned and normalized.",
    bounds=("max_enumerated_outcomes", "max_rational_bits"),
    source="RV-LAW-001",
    result_kind="distribution",
    example_result=((Fraction(2), Fraction(1)),),
    values=(2, 2),
    masses=(Fraction(1, 2), Fraction(1, 2)),
)
def induced_distribution(
    values: Sequence[Exact],
    masses: Sequence[Exact],
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> FiniteLaw:
    """Group probabilities by value, retaining zero-mass image points."""
    check_size(values, limits)
    weights = normalized_masses(masses, limits)
    if len(values) != len(weights):
        raise ValueError("Expected one random-variable value per outcome")
    return _aggregate(tuple(rational(v, limits) for v in values), weights, limits)


@authorized_tool(
    description="Apply an exact affine transformation to a finite distribution law.",
    formula="Y = scale·X + shift; P(Y=y) = Σ_{x : scale·x+shift=y} P(X=x)",
    applicability="Finite normalized law and exact rational scale and shift.",
    bounds=("max_enumerated_outcomes", "max_rational_bits"),
    source="RV-LAW-001",
    result_kind="distribution",
    example_result=((Fraction(-1), Fraction(1)),),
    distribution=((2, 1),),
    scale=-2,
    shift=3,
)
def affine_distribution(
    distribution: Distribution,
    scale: Exact,
    shift: Exact,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> FiniteLaw:
    """Transform every image point and combine masses if the scale is zero."""
    weights = _distribution(distribution, limits)
    a, b = rational(scale, limits), rational(shift, limits)
    return _aggregate(
        tuple(rational(a * x + b, limits) for x in weights),
        tuple(weights.values()),
        limits,
    )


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


def discrete_pmf(
    distribution: Distribution, x: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the mass of a single outcome of a finite discrete variable."""
    return _distribution(distribution, limits).get(rational(x, limits), Fraction(0))


def discrete_cdf(
    distribution: Distribution, x: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return P(X <= x), including a possible atom at x."""
    threshold = rational(x, limits)
    masses = _distribution(distribution, limits)
    return sum_exact(
        tuple(p for outcome, p in masses.items() if outcome <= threshold), limits=limits
    )


def discrete_interval(
    distribution: Distribution,
    lower: Exact,
    upper: Exact,
    include_lower: bool,
    include_upper: bool,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Sum masses in an interval with explicit endpoint inclusion."""
    lo, hi = ordered_bounds(lower, upper, limits)
    if type(include_lower) is not bool or type(include_upper) is not bool:
        raise TypeError("Endpoint inclusion flags must be booleans")
    return sum_exact(
        tuple(
            p
            for x, p in _distribution(distribution, limits).items()
            if (lo < x or (lo == x and include_lower))
            and (x < hi or (x == hi and include_upper))
        ),
        limits=limits,
    )


def _moment_about(
    masses: dict[Fraction, Fraction], order: int, center: Fraction, limits: MathSettings
) -> Fraction:
    return sum_exact(
        tuple(
            rational(p * bounded_power(x - center, order, limits), limits)
            for x, p in masses.items()
            if p
        ),
        limits=limits,
    )


def discrete_moment(
    distribution: Distribution, order: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return E[X^order] for an integer order >= 0."""
    check_count(order, limits)
    return _moment_about(
        _distribution(distribution, limits), order, Fraction(0), limits
    )


@authorized_tool(
    description="Centered moment of a finite discrete law.",
    formula="E[(X−E[X])^order]",
    applicability="A normalized finite rational law and a nonnegative integer order.",
    bounds=("max_count_input", "max_enumerated_outcomes", "max_rational_bits"),
    source="RV-MOMENT-001",
    result_kind="moment",
    example_result=Fraction(1),
    distribution=((0, Fraction(1, 2)), (2, Fraction(1, 2))),
    order=2,
)
def discrete_centered_moment(
    distribution: Distribution, order: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the exact moment about the exact expectation."""
    check_count(order, limits)
    masses = _distribution(distribution, limits)
    return _moment_about(masses, order, _mean(masses, limits), limits)
