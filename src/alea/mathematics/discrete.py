"""Mass functions and selected event probabilities for standard discrete laws."""

import math
from fractions import Fraction

from alea.mathematics.arithmetic import sum_exact
from alea.mathematics.tooling import authorized_tool
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    MathLimitError,
    bounded_power,
    check_count,
    check_integer,
    probability,
    rational,
)
from alea.settings import MathSettings


def bernoulli_pmf(
    k: int, p: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the mass at k for one Bernoulli trial."""
    check_integer(k, limits)
    success = probability(p, limits)
    return {0: 1 - success, 1: success}.get(k, Fraction(0))


def _binomial(k: int, n: int, p: Fraction, limits: MathSettings) -> Fraction:
    if not 0 <= k <= n:
        return Fraction(0)
    if p in (0, 1):
        return Fraction(k == n * p)
    mass = bounded_power(p, k, limits) * bounded_power(1 - p, n - k, limits)
    return rational(mass * math.comb(n, k), limits)


def binomial_pmf(
    k: int, n: int, p: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return P(X=k) for n independent trials with constant success probability."""
    check_count(n, limits)
    check_integer(k, limits)
    return _binomial(k, n, probability(p, limits), limits)


def binomial_interval(
    lower: int, upper: int, n: int, p: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the exact probability of lower <= X <= upper."""
    check_count(n, limits)
    check_integer(lower, limits)
    check_integer(upper, limits)
    success = probability(p, limits)
    if lower > upper:
        raise ValueError("Require lower <= upper")
    if success in (0, 1):
        return Fraction(lower <= n * success <= upper)
    start, stop = max(lower, 0), min(upper, n)
    if start > stop:
        return Fraction(0)
    if start == 0 and stop == n:
        return Fraction(1)
    if stop - start + 1 > limits.max_enumerated_outcomes:
        raise MathLimitError("Binomial interval exceeds math.max_enumerated_outcomes")
    mass = _binomial(start, n, success, limits)
    masses = [mass]
    odds = success / (1 - success)
    for k in range(start, stop):
        mass = rational(mass * odds * Fraction(n - k, k + 1), limits)
        masses.append(mass)
    return sum_exact(masses, limits=limits)


def _geometric_rate(p: Exact, limits: MathSettings) -> Fraction:
    success = probability(p, limits)
    if not success:
        raise ValueError("Geometric success probability must be positive")
    return success


def geometric_pmf(
    k: int, p: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return mass at trial k for the first success, counting from one."""
    check_integer(k, limits)
    success = _geometric_rate(p, limits)
    if k < 1:
        return Fraction(0)
    return rational(bounded_power(1 - success, k - 1, limits) * success, limits)


def geometric_cdf(
    k: int, p: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return P(X<=k) for the trial index of the first success."""
    check_integer(k, limits)
    success = _geometric_rate(p, limits)
    return rational(1 - bounded_power(1 - success, max(0, k), limits), limits)


def hypergeometric_pmf(
    k: int,
    population: int,
    successes: int,
    draws: int,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Return mass for k successes in uniformly sampled draws without replacement."""
    check_integer(k, limits)
    start, stop = _hypergeometric_support(population, successes, draws, limits)
    if not start <= k <= stop:
        return Fraction(0)
    return _hypergeometric(k, population, successes, draws, limits)


def _hypergeometric_support(
    population: int, successes: int, draws: int, limits: MathSettings
) -> tuple[int, int]:
    for count in (population, successes, draws):
        check_count(count, limits)
    if population == 0 or max(successes, draws) > population:
        raise ValueError(
            "Require a positive population and feasible successes and draws"
        )
    return max(0, draws - (population - successes)), min(successes, draws)


def _hypergeometric(
    k: int, population: int, successes: int, draws: int, limits: MathSettings
) -> Fraction:
    numerator = math.comb(successes, k) * math.comb(population - successes, draws - k)
    return rational(Fraction(numerator, math.comb(population, draws)), limits)


def hypergeometric_interval(
    lower: int,
    upper: int,
    population: int,
    successes: int,
    draws: int,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Return a closed interval probability for sampling without replacement."""
    check_integer(lower, limits)
    check_integer(upper, limits)
    if lower > upper:
        raise ValueError("Require lower <= upper")
    start, stop = _hypergeometric_support(population, successes, draws, limits)
    lo, hi = max(lower, start), min(upper, stop)
    if (lo, hi) == (start, stop):
        return Fraction(1)
    if lo > hi:
        return Fraction(0)
    if hi - lo + 1 > limits.max_enumerated_outcomes:
        raise MathLimitError(
            "Hypergeometric interval exceeds math.max_enumerated_outcomes"
        )
    mass = _hypergeometric(lo, population, successes, draws, limits)
    masses = [mass]
    failures = population - successes
    for k in range(lo, hi):
        ratio = Fraction(
            (successes - k) * (draws - k), (k + 1) * (failures - draws + k + 1)
        )
        mass = rational(mass * ratio, limits)
        masses.append(mass)
    return sum_exact(masses, limits=limits)


def poisson_pmf(k: int, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> float:
    """Approximate Poisson mass in the log domain to avoid factorial overflow."""
    check_integer(k, limits)
    lam = rational(rate, limits)
    if lam < 0:
        raise ValueError("Poisson rate must be nonnegative")
    if k < 0:
        return 0.0
    if lam == 0:
        return float(k == 0)
    try:
        magnitude = float(lam)
    except OverflowError:
        # With bounded k, a rate beyond binary64 puts its mass below float range.
        return 0.0
    log_rate = math.log(lam.numerator) - math.log(lam.denominator)
    return min(1.0, math.exp(k * log_rate - magnitude - math.lgamma(k + 1)))


def poisson_interval(
    lower: int, upper: int, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Approximate a closed interval by recurrence away from its largest mass."""
    check_integer(lower, limits)
    check_integer(upper, limits)
    lam = rational(rate, limits)
    if lower > upper or lam < 0:
        raise ValueError("Require lower <= upper and a nonnegative Poisson rate")
    lo = max(lower, 0)
    if lo > upper:
        return 0.0
    if not lam:
        return float(lo == 0)
    if upper - lo + 1 > limits.max_enumerated_outcomes:
        raise MathLimitError("Poisson interval exceeds math.max_enumerated_outcomes")
    mode = max(lo, min(upper, lam.numerator // lam.denominator))
    peak = poisson_pmf(mode, lam, limits=limits)
    if not peak:
        return 0.0
    rate_float = float(lam)
    masses = [peak]
    mass = peak
    for k in range(mode, lo, -1):
        mass *= k / rate_float
        masses.append(mass)
    mass = peak
    for k in range(mode + 1, upper + 1):
        mass *= rate_float / k
        masses.append(mass)
    return min(1.0, math.fsum(masses))


def _poisson_tail(k: int, rate: Exact, upper: bool, limits: MathSettings) -> float:
    """Sum the side away from the mode with a geometric remainder bound."""
    check_integer(k, limits)
    lam = rational(rate, limits)
    if lam < 0:
        raise ValueError("Poisson rate must be nonnegative")
    if k < 0:
        return float(upper)
    if not lam:
        return float(not upper)

    # For k below the mode sum down from k. Otherwise sum up from k+1.
    sum_upper = k >= lam.numerator // lam.denominator
    index = k + int(sum_upper)
    try:
        magnitude = float(lam)
    except OverflowError as error:
        if upper:
            return 1.0
        raise MathLimitError("Poisson lower tail is below binary64 range") from error
    log_rate = (
        math.log(magnitude)
        if magnitude
        else (math.log(lam.numerator) - math.log(lam.denominator))
    )
    log_first = index * log_rate - magnitude - math.lgamma(index + 1)
    # Sum relative to the first term. This avoids rounding each term to zero
    # when the aggregate still fits in binary64.
    terms = [1.0]
    partial = 1.0
    tolerance = limits.float_rel_tol
    if not math.isfinite(tolerance) or not 0 < tolerance < 1:
        raise ValueError("Poisson tail requires a relative tolerance in (0,1)")
    while True:
        ratio = float(lam / (index + 1) if sum_upper else index / lam)
        next_term = terms[-1] * ratio
        if ratio < 1 and next_term <= tolerance * partial * (1 - ratio):
            break
        if len(terms) >= limits.max_enumerated_outcomes:
            raise MathLimitError("Poisson tail exceeds math.max_enumerated_outcomes")
        terms.append(next_term)
        partial += next_term
        index += 1 if sum_upper else -1

    log_tail = log_first + math.log(math.fsum(terms))
    if upper != sum_upper:
        return -math.expm1(min(0.0, log_tail))
    tail = math.exp(min(0.0, log_tail))
    if not tail:
        raise MathLimitError("Poisson tail underflows binary64")
    return tail


@authorized_tool(
    description="Poisson cumulative probability at an inclusive integer threshold.",
    formula="P(X ≤ k) = Σ_{j=0}^k exp(−λ) λ^j/j!",
    applicability="Nonnegative exact rate and integer threshold. Bounded binary64 sum.",
    bounds=("max_count_input", "max_enumerated_outcomes", "max_rational_bits"),
    source="DIST-POISSON-RANGE-001",
    result_kind="probability",
    example_result=math.exp(-1),
    k=0,
    rate=1,
)
def poisson_cdf(k: int, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS) -> float:
    """Approximate P(X≤k), summing a small lower tail directly."""
    return _poisson_tail(k, rate, False, limits)


@authorized_tool(
    description="Poisson survival probability strictly above an integer threshold.",
    formula="P(X > k) = Σ_{j=k+1}^∞ exp(−λ) λ^j/j!",
    applicability="Nonnegative exact rate and integer threshold. Bounded binary64 sum.",
    bounds=("max_count_input", "max_enumerated_outcomes", "max_rational_bits"),
    source="DIST-POISSON-RANGE-001",
    result_kind="probability",
    example_result=1 - math.exp(-1),
    k=0,
    rate=1,
)
def poisson_survival(
    k: int, rate: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> float:
    """Approximate P(X>k), summing a small upper tail directly."""
    return _poisson_tail(k, rate, True, limits)
