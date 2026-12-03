import itertools
import math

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
