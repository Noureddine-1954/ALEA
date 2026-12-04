import itertools
import math
from fractions import Fraction

import pytest

from alea import tools
from alea.settings import MathSettings


def test_empty_selections() -> None:
    assert tools.factorial(0) == tools.arrangement(0, 0) == tools.combination(0, 0) == 1
    assert tools.ordered_with_replacement(0, 0) == tools.power_set_size(0) == 1
    assert tools.ordered_with_replacement(0, 2) == 0
    assert tools.count_product([]) == tools.permutation_with_repetition([]) == 1
    assert tools.count_product([9, 0, 3]) == 0
    assert tools.binomial_expansion(0) == (1,)


@pytest.mark.parametrize("n", range(8))
def test_counts_against_enumeration_and_identities(n: int) -> None:
    population = range(n)
    assert tools.factorial(n) == len(list(itertools.permutations(population)))
    for k in range(n + 1):
        ordered = tools.arrangement(n, k)
        unordered = tools.combination(n, k)
        assert ordered == len(list(itertools.permutations(population, k)))
        assert unordered == len(list(itertools.combinations(population, k)))
        assert unordered == tools.combination(n, n - k)
        assert ordered == unordered * tools.factorial(k)
    for k in range(4):
        words = len(list(itertools.product(population, repeat=k)))
        assert tools.ordered_with_replacement(n, k) == tools.count_product([n] * k)
        assert tools.ordered_with_replacement(n, k) == words
    row = tools.binomial_expansion(n)
    assert row == tuple(tools.combination(n, k) for k in range(n + 1))
    assert sum(row) == tools.power_set_size(n)
    assert sum(c * 2 ** (n - k) * 3**k for k, c in enumerate(row)) == (2 + 3) ** n


def test_multiset_orders() -> None:
    words = set(itertools.permutations("AABBC"))
    assert tools.permutation_with_repetition((2, 2, 0, 1)) == len(words)
    assert tools.permutation_with_repetition((0, 0)) == 1
    assert tools.permutation_with_repetition((10,)) == 1


@pytest.mark.parametrize("n", [0, 1, 2, 8, 128, 512])
def test_binomial_terms_against_pascal_recurrence(n: int) -> None:
    row = [1]
    for _ in range(n):
        row = [a + b for a, b in zip([0, *row], [*row, 0], strict=True)]
    terms = tools.binomial_terms(n)
    assert terms == tuple(
        tools.BinomialTerm(coefficient, n - k, k) for k, coefficient in enumerate(row)
    )
    assert row == row[::-1]
    assert sum(row) == 1 << n


@pytest.mark.parametrize(
    ("a", "b"), [(0, 0), (0, -3), (4, -4), (Fraction(2, 7), Fraction(-3, 5))]
)
def test_binomial_evaluation_against_independent_expansion(
    a: int | Fraction, b: int | Fraction
) -> None:
    for n in range(9):
        # Distribute the product by choosing an operand from each factor.
        reference = sum(
            math.prod(factors) for factors in itertools.product((a, b), repeat=n)
        )
        assert tools.binomial_evaluate(a, b, n) == reference


def test_binomial_evaluation_limits() -> None:
    limits = MathSettings(max_enumerated_outcomes=2, max_rational_bits=1024)
    assert tools.binomial_evaluate(1, 1, 800, limits=limits) == 2**800
    assert tools.binomial_evaluate(Fraction(1, 2), Fraction(-1, 4), 500) == Fraction(
        1, 4**500
    )
    assert tools.binomial_evaluate(2**1000, -(2**1000), 100_000, limits=limits) == 0
    with pytest.raises(tools.MathLimitError, match="max_rational_bits"):
        tools.binomial_evaluate(1, 1, 1024, limits=limits)
    with pytest.raises(tools.MathLimitError, match="max_enumerated_outcomes"):
        tools.binomial_terms(2, limits=limits)
    with pytest.raises(TypeError):
        tools.binomial_terms(True)
    with pytest.raises(ValueError):
        tools.binomial_terms(-1)


def test_repeated_combinations_use_bounds_on_actual_inputs() -> None:
    limits = MathSettings(max_count_input=100_000, max_enumerated_outcomes=1)
    # A size-two choice is either a repeated type or a pair of different types.
    assert tools.combination_with_repetition(100_000, 2, limits=limits) == (
        100_000 + 100_000 * 99_999 // 2
    )
    assert tools.combination_with_repetition(2, 100_000, limits=limits) == 100_001
    assert tools.combination_with_repetition(0, 0, limits=limits) == 1
    assert tools.combination_with_repetition(0, 100_000, limits=limits) == 0
    with pytest.raises(tools.MathLimitError, match="max_count_input"):
        tools.combination_with_repetition(100_001, 0, limits=limits)


def test_stirling_accuracy_and_range() -> None:
    ratios = [
        tools.stirling_approximation(n) / tools.factorial(n)
        for n in (1, 5, 20, 100, 170)
    ]
    assert all(0 < ratio < 1 for ratio in ratios)
    assert ratios == sorted(ratios)
    assert math.isclose(ratios[-1], 1, rel_tol=0.0005)
    with pytest.raises(ValueError):
        tools.stirling_approximation(0)
    with pytest.raises(tools.MathLimitError, match="float range"):
        tools.stirling_approximation(171)


@pytest.mark.parametrize(
    ("name", "arguments", "error"),
    [
        ("factorial", {"n": True}, TypeError),
        ("factorial", {"n": -1}, ValueError),
        ("arrangement", {"n": 2, "k": 3}, ValueError),
        ("arrangement", {"n": False, "k": 0}, TypeError),
        ("combination", {"n": 3, "k": -1}, ValueError),
        ("combination", {"n": 3, "k": 4}, ValueError),
        ("combination", {"n": "3", "k": 1}, TypeError),
        ("ordered_with_replacement", {"n": 3, "k": 1.0}, TypeError),
        ("count_product", {"choices": (1, 0, -2)}, ValueError),
        ("count_product", {"choices": b""}, TypeError),
        ("permutation_with_repetition", {"multiplicities": (2, False)}, TypeError),
        ("binomial_expansion", {"n": 2.0}, TypeError),
        ("binomial_evaluate", {"a": True, "b": 0, "n": 0}, TypeError),
        ("binomial_evaluate", {"a": 0, "b": 0.5, "n": 2}, TypeError),
        ("binomial_evaluate", {"a": 0, "b": 1, "n": -1}, ValueError),
        ("binomial_evaluate", {"a": 0, "b": 1, "n": False}, TypeError),
        ("combination_with_repetition", {"n": 0, "k": -1}, ValueError),
        ("combination_with_repetition", {"n": 0, "k": False}, TypeError),
        ("power_set_size", {"n": -1}, ValueError),
        ("stirling_approximation", {"n": 2.0}, TypeError),
    ],
)
def test_invalid_combinatorics(
    name: str, arguments: dict[str, object], error: type[Exception]
) -> None:
    with pytest.raises(error):
        tools.TOOL_REGISTRY[name].call(arguments)


def test_count_and_enumeration_limits() -> None:
    limits = MathSettings(max_count_input=5, max_enumerated_outcomes=3)
    assert tools.factorial(5, limits=limits) == 120
    assert tools.binomial_expansion(2, limits=limits) == (1, 2, 1)
    with pytest.raises(tools.MathLimitError):
        tools.factorial(6, limits=limits)
    with pytest.raises(tools.MathLimitError):
        tools.binomial_expansion(3, limits=limits)
    with pytest.raises(tools.MathLimitError):
        tools.permutation_with_repetition([3, 3], limits=limits)
    with pytest.raises(tools.MathLimitError):
        tools.count_product([1] * 4, limits=limits)
    with pytest.raises(tools.MathLimitError):
        tools.count_product(range(10**50), limits=limits)
