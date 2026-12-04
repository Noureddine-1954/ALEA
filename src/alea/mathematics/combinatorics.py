"""Finite counting formulas for distinct choices and repeated objects."""

import math
from collections.abc import Sequence
from fractions import Fraction
from typing import NamedTuple, cast

from alea.mathematics.tooling import authorized_tool
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    MathLimitError,
    bounded_power,
    check_count,
    check_size,
    rational,
)
from alea.settings import MathSettings


def count_product(
    choices: Sequence[int], *, limits: MathSettings = DEFAULT_LIMITS
) -> int:
    """Multiply the number of available choices at each successive stage."""
    check_size(choices, limits)
    result = 1
    for count in choices:
        check_count(count, limits)
        result *= count
    return result


def ordered_with_replacement(
    n: int, k: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> int:
    """Count length-k words over n symbols, including the empty word."""
    check_count(n, limits)
    check_count(k, limits)
    # Both operands are integers and k was checked to be nonnegative.
    return cast(int, n**k)


def _selection(n: int, k: int, limits: MathSettings) -> None:
    check_count(n, limits)
    check_count(k, limits)
    if k > n:
        raise ValueError("Selection without replacement requires k <= n")


def arrangement(n: int, k: int, *, limits: MathSettings = DEFAULT_LIMITS) -> int:
    """Count ordered selections without replacement by the falling product."""
    _selection(n, k, limits)
    return math.perm(n, k)


def factorial(n: int, *, limits: MathSettings = DEFAULT_LIMITS) -> int:
    """Count permutations of n distinct objects by the product 1 through n."""
    check_count(n, limits)
    return math.factorial(n)


def permutation_with_repetition(
    multiplicities: Sequence[int], *, limits: MathSettings = DEFAULT_LIMITS
) -> int:
    """Count multiset orders by choosing positions for each successive group."""
    check_size(multiplicities, limits)
    total = 0
    result = 1
    for count in multiplicities:
        check_count(count, limits)
        total += count
        check_count(total, limits)
        result *= math.comb(total, count)
    return result


def combination(n: int, k: int, *, limits: MathSettings = DEFAULT_LIMITS) -> int:
    """Count unordered k-subsets of n distinct objects."""
    _selection(n, k, limits)
    return math.comb(n, k)


def power_set_size(n: int, *, limits: MathSettings = DEFAULT_LIMITS) -> int:
    """Count all subsets by the two inclusion choices per element."""
    check_count(n, limits)
    return 1 << n


def binomial_expansion(
    n: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> tuple[int, ...]:
    """Return C(n,k) in ascending k for the terms a^(n-k) b^k."""
    check_count(n, limits)
    if n + 1 > limits.max_enumerated_outcomes:
        raise MathLimitError("Coefficient row exceeds math.max_enumerated_outcomes")
    row = [1]
    for k in range(1, n + 1):
        row.append(row[-1] * (n - k + 1) // k)
    return tuple(row)


class BinomialTerm(NamedTuple):
    """A coefficient and the exponents of the first and second factors."""

    coefficient: int
    exponent_a: int
    exponent_b: int


def binomial_terms(
    n: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> tuple[BinomialTerm, ...]:
    """Return the formal monomials of (a+b)^n in ascending powers of b."""
    return tuple(
        BinomialTerm(coefficient, n - k, k)
        for k, coefficient in enumerate(binomial_expansion(n, limits=limits))
    )


@authorized_tool(
    description="Evaluate a binomial power exactly for rational factors.",
    formula="(a+b)^n = Σ C(n,k) a^(n-k) b^k",
    applicability="Exact rational a and b, integer n ≥ 0. Degree zero gives one.",
    bounds=("max_count_input", "max_rational_bits"),
    source="COMB-BINOMIAL-001",
    example_result=Fraction(27, 8),
    a=Fraction(1, 2),
    b=1,
    n=3,
)
def binomial_evaluate(
    a: Exact, b: Exact, n: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Evaluate the binomial identity without materializing the coefficient row."""
    check_count(n, limits)
    left, right = rational(a, limits), rational(b, limits)
    if n == 0:
        return rational(1, limits)
    return bounded_power(rational(left + right, limits), n, limits)


def stirling_approximation(n: int, *, limits: MathSettings = DEFAULT_LIMITS) -> float:
    """Approximate n! using the leading Stirling term in the log domain."""
    check_count(n, limits)
    if n == 0:
        raise ValueError("Stirling's approximation requires n >= 1")
    try:
        log_n = math.log(n)
        return math.exp((math.log(2 * math.pi) + log_n) / 2 + n * (log_n - 1))
    except OverflowError as error:
        raise MathLimitError("Stirling approximation exceeds float range") from error


def combination_with_repetition(
    n: int, k: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> int:
    """Count k unordered choices from n types with repetition (stars and bars)."""
    check_count(n, limits)
    check_count(k, limits)
    if n == 0:
        return int(k == 0)
    # Both user inputs are already bounded. The stars-and-bars argument is derived.
    return math.comb(n + k - 1, k)


def multinomial_coefficient(
    multiplicities: Sequence[int], *, limits: MathSettings = DEFAULT_LIMITS
) -> int:
    """Return the coefficient with exponents given by the multiplicities."""
    return permutation_with_repetition(multiplicities, limits=limits)
