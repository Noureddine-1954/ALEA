"""Independent enumeration, identities, domains and small-tail regressions."""

import math
from collections import Counter
from dataclasses import replace
from fractions import Fraction as F
from itertools import combinations, combinations_with_replacement, product

import pytest

from alea import tools
from alea.settings import MathSettings


def test_combinatorial_identities() -> None:
    for n, k in product(range(1, 6), range(6)):
        count = len(list(combinations_with_replacement(range(n), k)))
        assert tools.combination_with_repetition(n, k) == count
    assert tools.combination_with_repetition(0, 0) == 1
    assert tools.combination_with_repetition(0, 3) == 0
    assert tools.count_product((2, 3, 4)) == len(
        list(product(range(2), range(3), range(4)))
    )
    for n in range(1, 10):
        before = (0, *tools.binomial_expansion(n - 1), 0)
        row = tools.binomial_expansion(n)
        assert row == tuple(a + b for a, b in zip(before[:-1], before[1:], strict=True))
        assert row == row[::-1] and sum(row) == 2**n
    outcomes = Counter(sum(row) for row in product((0, 1), repeat=4))
    assert tools.multinomial_coefficient((2, 2)) == outcomes[2]


def test_event_identities_by_enumeration() -> None:
    a, b, c = {1, 2, 3}, {2, 4}, {2, 5}

    def p(outcomes: set[int]) -> F:
        return F(len(outcomes), 6)

    assert tools.union_probability(p(a), p(b), p(a & b)) == p(a | b)
    assert tools.inclusion_exclusion(
        p(a), p(b), p(c), p(a & b), p(a & c), p(b & c), p(a & b & c)
    ) == p(a | b | c)
    conditional = tools.conditional_probability(p(a & b), p(b))
    assert conditional == F(1, 2)
    assert tools.conditional_intersection(conditional, p(b)) == p(a & b)
    assert tools.independent_intersection(p(a), p(b)) == p(a & b)
    assert tools.is_independent(p(a), p(b), p(a & b))
    assert not tools.is_independent(p(b), p(c), p(b & c))
    rows = ((F(1, 3), F(1, 2)), (F(2, 3), F(1, 4)))
    paths = [tools.tree_path_probability(row) for row in rows]
    assert paths == [F(1, 6), F(1, 6)]
    assert (
        tools.tree_event_probability(paths) == tools.total_probability(rows) == F(1, 3)
    )
    assert tools.bayes(rows, 0) == tools.bayes(rows, 1) == F(1, 2)
    assert tools.total_probability(((0, 0), (1, 1))) == 1


def test_finite_discrete_endpoints() -> None:
    law = ((1, F(2, 3)), (3, F(1, 3)))
    assert tools.discrete_pmf(law, 2) == 0 and tools.discrete_pmf(law, 3) == F(1, 3)
    assert [tools.discrete_cdf(law, x) for x in range(5)] == [0, F(2, 3), F(2, 3), 1, 1]
    for left, right in product((False, True), repeat=2):
        expected = (F(2, 3) if left else 0) + (F(1, 3) if right else 0)
        assert tools.discrete_interval(law, 1, 3, left, right) == expected
    assert tools.discrete_interval(law, 1, 1, True, True) == F(2, 3)
    assert tools.discrete_interval(law, 1, 1, False, True) == 0
    assert tools.discrete_moment(law, 0) == 1
    assert tools.discrete_moment(law, 1) == tools.expectation(law)
    assert tools.discrete_moment(law, 2) - tools.expectation(
        law
    ) ** 2 == tools.variance(law)


def test_discrete_distribution_normalization() -> None:
    trials = Counter(sum(row) for row in product((0, 1), repeat=5))
    pmf = [tools.binomial_pmf(k, 5, F(1, 2)) for k in range(6)]
    assert pmf == [F(trials[k], 32) for k in range(6)] and sum(pmf) == 1
    assert tools.binomial_interval(2, 4, 5, F(1, 2)) == sum(pmf[2:5])
    assert tools.binomial_interval(-3, 100, 5, F(1, 2)) == 1
    assert tools.binomial_interval(6, 9, 5, F(1, 2)) == 0
    assert tools.binomial_pmf(0, 0, 1) == 1 and tools.binomial_pmf(0, 3, 1) == 0
    assert tools.bernoulli_pmf(-1, F(2, 3)) == 0
    assert sum(tools.bernoulli_pmf(k, F(2, 3)) for k in (0, 1)) == 1
    samples = Counter(sum(x < 3 for x in row) for row in combinations(range(7), 4))
    masses = [tools.hypergeometric_pmf(k, 7, 3, 4) for k in range(5)]
    assert sum(masses) == 1 and masses == [F(samples[k], 35) for k in range(5)]
    assert tools.hypergeometric_interval(1, 2, 7, 3, 4) == sum(masses[1:3])
    assert tools.hypergeometric_pmf(0, 1, 1, 0) == 1
    assert tools.hypergeometric_interval(-1, 9, 7, 3, 4) == 1
    assert tools.hypergeometric_interval(7, 9, 7, 3, 4) == 0
    for k in range(1, 12):
        pmf_k = tools.geometric_pmf(k, F(1, 3))
        assert pmf_k == tools.geometric_cdf(k, F(1, 3)) - tools.geometric_cdf(
            k - 1, F(1, 3)
        )
    assert tools.geometric_pmf(0, 1) == 0 and tools.geometric_pmf(1, 1) == 1
    assert tools.poisson_pmf(0, 0) == tools.poisson_interval(-1, 0, 0) == 1.0
    assert tools.poisson_pmf(-1, 2) == tools.poisson_interval(-3, -1, 2) == 0.0
    assert tools.poisson_interval(0, 160, 40) == pytest.approx(1.0, abs=1e-12)
    expected = math.exp(-3) * sum(3**k / math.factorial(k) for k in range(3, 7))
    assert tools.poisson_interval(3, 6, 3) == pytest.approx(expected, rel=1e-12)
    assert tools.poisson_pmf(1000, 1000) == pytest.approx(0.0126146113487215, rel=1e-11)


def test_continuous_distributions_and_tails() -> None:
    assert tools.uniform_pdf(10, 0, 2) == 0
    assert tools.uniform_cdf(-1, 0, 2) == 0 and tools.uniform_cdf(10, 0, 2) == 1
    assert tools.uniform_interval(-1, 3, 0, 2) == 1
    assert tools.uniform_interval(1, 1, 0, 2) == 0
    assert tools.uniform_mean(-3, 3) == 0 and tools.uniform_variance(-3, 3) == 3
    assert tools.exponential_cdf(-1, 2) == tools.exponential_pdf(-1, 2) == 0
    assert tools.exponential_mean(3) == F(1, 3)
    assert tools.exponential_variance(3) == F(1, 9)
    tiny = F(1, 10**18)
    assert tools.exponential_cdf(tiny, 1) == pytest.approx(1e-18, rel=1e-12, abs=0)
    far = tools.exponential_interval(40, 40 + tiny, 1)
    assert far == pytest.approx(math.exp(-40) * 1e-18, rel=1e-12, abs=0)
    right = tools.normal_interval(9, 10, 0, 1)
    assert right == pytest.approx(1.1285122074236e-19, rel=1e-12, abs=0)
    assert right == tools.normal_interval(-10, -9, 0, 1)
    short = tools.normal_interval(8, 8 + tiny, 0, 1)
    assert short == pytest.approx(5.0522710835369e-33, rel=1e-12, abs=0)
    assert tools.normal_interval(1, 1, 0, 1) == 0
    assert tools.normal_interval(-40, 40, 0, 1) == 1
    assert tools.normal_cdf(-9, 0, 1) > 0
    assert tools.normal_pdf(2, 2, 1) == tools.normal_pdf(0, 0, 1)
    assert tools.normal_mean(-3, 2) == -3 and tools.normal_variance(2) == 4


@pytest.mark.parametrize(
    ("tool", "args"),
    [
        ("add", {"a": True, "b": 3}),
        ("subtract", {"a": "1", "b": 0}),
        ("multiply", {"a": 1.5, "b": 3}),
        ("divide", {"a": 1, "b": 0}),
        ("power", {"base": 0, "exponent": -1}),
        ("sum_exact", {"values": "12"}),
        ("combination_with_repetition", {"n": -1, "k": 2}),
        ("multinomial_coefficient", {"multiplicities": (True, 1)}),
        ("union_probability", {"p_a": 1, "p_b": 1, "p_ab": 0}),
        (
            "inclusion_exclusion",
            {
                "p_a": F(1, 2),
                "p_b": F(1, 2),
                "p_c": F(1, 2),
                "p_ab": 0,
                "p_ac": 0,
                "p_bc": 0,
                "p_abc": 0,
            },
        ),
        ("conditional_probability", {"p_ab": 0, "p_b": 0}),
        ("conditional_intersection", {"p_a_given_b": 1, "p_b": 0}),
        ("independent_intersection", {"p_a": 2, "p_b": 0}),
        ("is_independent", {"p_a": 1, "p_b": 1, "p_ab": 0}),
        ("total_probability", {"partition": ((F(1, 3), 1),)}),
        ("bayes", {"partition": ((1, 0),), "index": 0}),
        ("tree_path_probability", {"branches": (2, 0)}),
        ("tree_event_probability", {"paths": (1, 1)}),
        ("discrete_pmf", {"distribution": ((0, F(1, 2)),), "x": 0}),
        ("discrete_cdf", {"distribution": ((0, F(1, 2)), (0, F(1, 2))), "x": 0}),
        (
            "discrete_interval",
            {
                "distribution": ((0, 1),),
                "lower": 0,
                "upper": 0,
                "include_lower": 1,
                "include_upper": True,
            },
        ),
        ("discrete_moment", {"distribution": ((0, 1),), "order": -1}),
        ("bernoulli_pmf", {"k": True, "p": 1}),
        ("binomial_pmf", {"k": 3, "n": 2, "p": 2}),
        ("binomial_interval", {"lower": 2, "upper": 1, "n": 2, "p": 1}),
        ("geometric_pmf", {"k": 1, "p": 0}),
        ("geometric_cdf", {"k": 1, "p": 2}),
        ("hypergeometric_pmf", {"k": 5, "population": 2, "successes": 3, "draws": 1}),
        (
            "hypergeometric_interval",
            {
                "lower": 2,
                "upper": 1,
                "population": 2,
                "successes": 1,
                "draws": 1,
            },
        ),
        ("poisson_pmf", {"k": 0, "rate": -1}),
        ("poisson_interval", {"lower": 0, "upper": 1, "rate": -1}),
        ("uniform_pdf", {"x": -1, "a": 2, "b": 1}),
        ("uniform_cdf", {"x": 0, "a": 0, "b": 0}),
        ("uniform_interval", {"lower": 2, "upper": 1, "a": 0, "b": 2}),
        ("uniform_mean", {"a": 1, "b": 0}),
        ("uniform_variance", {"a": 0, "b": 0}),
        ("exponential_pdf", {"x": -2, "rate": 0}),
        ("exponential_cdf", {"x": 0, "rate": -2}),
        ("exponential_interval", {"lower": 2, "upper": 1, "rate": 1}),
        ("exponential_mean", {"rate": 0}),
        ("exponential_variance", {"rate": -1}),
        ("normal_pdf", {"x": 0, "mean": 0, "sigma": 0}),
        ("normal_cdf", {"x": 0, "mean": 0, "sigma": -1}),
        ("normal_interval", {"lower": 0, "upper": -1, "mean": 0, "sigma": 1}),
        ("normal_mean", {"mean": 5, "sigma": 0}),
        ("normal_variance", {"sigma": -1}),
    ],
)
def test_new_tools_reject_incompatible_inputs(
    tool: str, args: dict[str, object]
) -> None:
    with pytest.raises((TypeError, ValueError)):
        tools.TOOL_REGISTRY[tool].call(args)


def test_exact_composition_and_limits() -> None:
    assert tools.add(F(1, 3), F(1, 7)) == F(10, 21)
    assert tools.multiply(tools.subtract(1, F(1, 3)), F(3, 2)) == 1
    assert tools.power(F(2, 3), -2) == tools.divide(9, 4) == F(9, 4)
    assert tools.sum_exact([]) == 0 and tools.power(0, 0) == 1
    short = replace(MathSettings(), max_rational_bits=4, max_enumerated_outcomes=2)
    with pytest.raises(tools.MathLimitError):
        tools.power(F(2, 3), 6, limits=short)
    with pytest.raises(tools.MathLimitError):
        tools.poisson_interval(0, 3, 2, limits=short)
    with pytest.raises(tools.MathLimitError):
        tools.binomial_interval(0, 7, 8, F(1, 2), limits=short)
