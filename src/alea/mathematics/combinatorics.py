"""Finite counting formulas for distinct choices and repeated objects."""

import math
from collections.abc import Sequence
from typing import cast

from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    MathLimitError,
    check_count,
    check_size,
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
