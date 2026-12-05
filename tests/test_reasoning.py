"""Offline checks with exact hand calculations and small independent oracles."""

from fractions import Fraction
from itertools import product

import pytest

from alea.reasoning import (
    bayes,
    binomial_interval,
    binomial_pmf,
    conditional_probability,
)
from alea.reasoning.probability import (
    Bernoulli,
    Beta,
    brier_score,
    empirical_probability,
    expected_loss,
    laplace_probability,
    normalize_log_weights,
)


def test_empirical_bernoulli_and_binomial() -> None:
    p = empirical_probability(2, 3)
    assert p == Fraction(2, 3)
    assert empirical_probability(0, 3) == 0
    assert empirical_probability(3, 3) == 1
    assert Bernoulli(p).mean == p
    assert Bernoulli(p).variance == Fraction(2, 9)
    assert Bernoulli(0).variance == Bernoulli(1).variance == 0
    for k in range(5):
        enumerated = sum(trials.count("S") == k for trials in product("SSF", repeat=4))
        assert binomial_pmf(k, 4, p) == Fraction(enumerated, 81)
    assert binomial_interval(0, 4, 4, p) == 1
    assert binomial_pmf(4, 4, 1) == binomial_pmf(0, 4, 0) == 1


def test_conditional_bayes_and_beta_update() -> None:
    prior = Fraction(1, 4)
    partition = [(prior, Fraction(3, 4)), (1 - prior, Fraction(1, 4))]
    assert conditional_probability(Fraction(3, 16), Fraction(3, 8)) == Fraction(1, 2)
    assert bayes(partition, 0) == Fraction(1, 2)
    uniform = Beta(1, 1)
    assert uniform.variance == Fraction(1, 12)
    assert uniform.posterior(0, 0) == uniform
    posterior = uniform.posterior(3, 1)
    assert posterior == Beta(4, 2)
    assert posterior.mean == Fraction(2, 3)
    assert posterior.variance == Fraction(2, 63)
    assert posterior.posterior(2, 1) == uniform.posterior(5, 2)
    assert Beta(Fraction(1, 2), Fraction(1, 2)).variance == Fraction(1, 8)


def test_smoothing_normalization_expected_loss_and_brier() -> None:
    assert sum(laplace_probability(c, 3, 3) for c in (2, 1, 0)) == 1
    assert laplace_probability(0, 0, 3) == Fraction(1, 3)
    assert normalize_log_weights((-1000, -1000, -float("inf"))) == (0.5, 0.5, 0)
    assert normalize_log_weights((-1e308, 1e308)) == (0, 1)
    assert normalize_log_weights((-912, -913)) == pytest.approx(
        normalize_log_weights((0, -1))
    )
    assert expected_loss([(Fraction(3, 4), 0), (Fraction(1, 4), 3)]) == Fraction(3, 4)
    assert brier_score([(Fraction(3, 4), True), (Fraction(1, 2), False)]) == Fraction(
        5, 32
    )
    assert brier_score([(0, True), (1, False)]) == 1


def test_invalid_domains() -> None:
    with pytest.raises(ValueError):
        empirical_probability(0, 0)
    with pytest.raises(ValueError):
        empirical_probability(3, 2)
    with pytest.raises(TypeError):
        empirical_probability(True, 2)
    with pytest.raises(ValueError):
        Bernoulli(Fraction(-1, 2))
    with pytest.raises(ValueError):
        Beta(0, 2)
    with pytest.raises(ValueError):
        Beta(1, 1).posterior(-1, 2)
    with pytest.raises(TypeError):
        Beta(1, 1).posterior(1, False)
    with pytest.raises(ValueError):
        conditional_probability(0, 0)
    with pytest.raises(ValueError):
        bayes([(1, 0)], 0)
    with pytest.raises(ValueError):
        laplace_probability(1, 3, 1)
    for weights in ((), (-float("inf"),), (float("nan"),), (float("inf"),)):
        with pytest.raises(ValueError):
            normalize_log_weights(weights)
    with pytest.raises(ValueError):
        expected_loss([(Fraction(1, 2), 1)])
    with pytest.raises(ValueError):
        expected_loss([(1, -1)])
    with pytest.raises(ValueError):
        brier_score([])
