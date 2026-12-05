"""Exact probability estimates and stable normalization of log weights."""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from alea.mathematics.arithmetic import sum_exact
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    check_count,
    check_size,
    probability,
    rational,
)
from alea.settings import MathSettings


def empirical_probability(
    successes: int, trials: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return the observed frequency s/n for a nonempty sample."""
    check_count(successes, limits)
    check_count(trials, limits)
    if not 0 <= successes <= trials or not trials:
        raise ValueError("Require 0 <= successes <= trials and trials > 0")
    return Fraction(successes, trials)


@dataclass(frozen=True)
class Bernoulli:
    """Bernoulli model for one trial with a specified success probability."""

    p: Exact

    def __post_init__(self) -> None:
        probability(self.p, DEFAULT_LIMITS)

    @property
    def mean(self) -> Fraction:
        """E[X] = p."""
        return Fraction(self.p)

    @property
    def variance(self) -> Fraction:
        """Var(X) = p(1-p)."""
        return self.mean * (1 - self.mean)


@dataclass(frozen=True)
class Beta:
    """Beta distribution on an unknown Bernoulli probability."""

    alpha: Exact
    beta: Exact

    def __post_init__(self) -> None:
        if (
            min(
                rational(self.alpha, DEFAULT_LIMITS),
                rational(self.beta, DEFAULT_LIMITS),
            )
            <= 0
        ):
            raise ValueError("Beta shape parameters must be positive")

    def posterior(self, successes: int, failures: int) -> "Beta":
        """Update under conditionally independent trials with one common rate."""
        check_count(successes, DEFAULT_LIMITS)
        check_count(failures, DEFAULT_LIMITS)
        return Beta(self.alpha + successes, self.beta + failures)

    @property
    def mean(self) -> Fraction:
        """Posterior parameter mean, also the predictive rate of one such trial."""
        return Fraction(self.alpha) / (self.alpha + self.beta)

    @property
    def variance(self) -> Fraction:
        """Parameter variance, distinct from predictive Bernoulli variance."""
        return self.mean * (1 - self.mean) / (self.alpha + self.beta + 1)


def laplace_probability(
    count: int, total: int, categories: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Estimate one category's mass as (count + 1)/(total + categories)."""
    for value in (count, total, categories):
        check_count(value, limits)
    if not categories or count > total or (categories == 1 and count != total):
        raise ValueError("Inconsistent category and observation counts")
    return Fraction(count + 1, total + categories)


def normalize_log_weights(
    log_weights: Sequence[float], *, limits: MathSettings = DEFAULT_LIMITS
) -> tuple[float, ...]:
    """Normalize log weights after max subtraction, allowing zero-weight -inf."""
    check_size(log_weights, limits)
    if not log_weights or any(
        math.isnan(weight) or weight == math.inf for weight in log_weights
    ):
        raise ValueError("Expected log weights that are finite or negative infinity")
    peak = max(log_weights)
    if peak == -math.inf:
        raise ValueError("Total weight is zero")
    weights = tuple(math.exp(weight - peak) for weight in log_weights)
    total = math.fsum(weights)
    return tuple(weight / total for weight in weights)


def expected_loss(
    outcomes: Sequence[tuple[Exact, Exact]], *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return sum of probability times nonnegative loss for a complete partition."""
    check_size(outcomes, limits)
    terms = [(probability(p, limits), rational(loss, limits)) for p, loss in outcomes]
    if sum_exact([p for p, _ in terms], limits=limits) != 1:
        raise ValueError("Outcome probabilities must sum to one")
    if any(loss < 0 for _, loss in terms):
        raise ValueError("Losses must be nonnegative")
    return sum_exact([p * loss for p, loss in terms], limits=limits)


def brier_score(
    forecasts: Sequence[tuple[Exact, bool]], *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return mean squared probability error against observed binary outcomes."""
    check_size(forecasts, limits)
    if not forecasts:
        raise ValueError("Brier score requires observed outcomes")
    errors: list[Fraction] = []
    for forecast, observed in forecasts:
        if type(observed) is not bool:
            raise TypeError("Expected a verified binary outcome")
        errors.append((probability(forecast, limits) - int(observed)) ** 2)
    return rational(sum_exact(errors, limits=limits) / len(errors), limits)
