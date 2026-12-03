import math
from fractions import Fraction

import pytest

from alea import tools
from alea.settings import MathSettings


def test_die_bet_from_payouts_and_stake() -> None:
    gains = [(2 if face in {5, 6} else 0) - 1 for face in range(1, 7)]
    win = tools.uniform_probability(gains.count(1), len(gains))
    lose = tools.complement_probability(win)
    assert lose == tools.uniform_probability(gains.count(-1), len(gains))
    law = [(1, win), (-1, lose)]
    mean = tools.expectation(law)
    var = tools.variance(law)
    assert (win, lose, mean, var) == (
        Fraction(1, 3),
        Fraction(2, 3),
        Fraction(-1, 3),
        Fraction(8, 9),
    )
    assert all(type(value) is Fraction for value in (win, lose, mean, var))
    assert mean == Fraction(sum(gains), len(gains))
    assert var == sum((gain - mean) ** 2 for gain in gains) / len(gains)
    assert math.isclose(tools.standard_deviation(law), math.sqrt(8) / 3)


def test_complement_identity_and_boundaries() -> None:
    for total in range(1, 16):
        for favorable in range(total + 1):
            p = tools.uniform_probability(favorable, total)
            q = tools.complement_probability(p)
            assert q == Fraction(total - favorable, total)
            assert tools.complement_probability(q) == p
    assert type(tools.complement_probability(1)) is Fraction


def test_exact_moments_and_translation() -> None:
    p = Fraction("0.25")
    law = [(Fraction(-3, 2), p), (Fraction(1, 2), 1 - p)]
    assert tools.expectation(law) == 0
    assert tools.variance(law) == Fraction(3, 4)
    shifted = [(x + 10**100, mass) for x, mass in law]
    assert tools.expectation(shifted) == 10**100
    assert tools.variance(shifted) == tools.variance(law)
    assert tools.variance(law) == sum(x * x * mass for x, mass in law)


def test_degenerate_and_rational_roots() -> None:
    assert tools.variance([(2, 1), (3, 0)]) == tools.standard_deviation([(2, 1)]) == 0
    root = tools.standard_deviation(
        [(Fraction(-2, 3), Fraction(1, 2)), (Fraction(2, 3), Fraction(1, 2))]
    )
    assert type(root) is Fraction and root == Fraction(2, 3)


@pytest.mark.parametrize("exponent", [-700, 700])
def test_representable_root_of_extreme_variance(exponent: int) -> None:
    scale = Fraction(2) ** exponent
    root = tools.standard_deviation([(0, Fraction(1, 3)), (scale, Fraction(2, 3))])
    assert type(root) is float
    assert math.isclose(root, math.ldexp(math.sqrt(2) / 3, exponent), rel_tol=1e-15)


@pytest.mark.parametrize("exponent", [-1200, 1200])
def test_unrepresentable_irrational_root(exponent: int) -> None:
    scale = Fraction(2) ** exponent
    with pytest.raises(tools.MathLimitError, match="float range"):
        tools.standard_deviation([(0, Fraction(1, 3)), (scale, Fraction(2, 3))])


@pytest.mark.parametrize(
    ("name", "arguments", "error"),
    [
        ("uniform_probability", {"favorable": 0, "total": 0}, ValueError),
        ("uniform_probability", {"favorable": -1, "total": 3}, ValueError),
        ("uniform_probability", {"favorable": 4, "total": 3}, ValueError),
        ("uniform_probability", {"favorable": False, "total": 1}, TypeError),
        ("uniform_probability", {"favorable": 1, "total": 3.0}, TypeError),
        ("complement_probability", {"p": -1}, ValueError),
        ("complement_probability", {"p": Fraction(4, 3)}, ValueError),
        ("complement_probability", {"p": True}, TypeError),
        ("complement_probability", {"p": 0.5}, TypeError),
        ("complement_probability", {"p": "1/2"}, TypeError),
    ],
)
def test_invalid_probabilities(
    name: str, arguments: dict[str, object], error: type[Exception]
) -> None:
    with pytest.raises(error):
        tools.TOOL_REGISTRY[name].call(arguments)


@pytest.mark.parametrize("name", ["expectation", "variance", "standard_deviation"])
@pytest.mark.parametrize(
    ("law", "error"),
    [
        ([], ValueError),
        ([(0, Fraction(1, 2))], ValueError),
        ([(0, -1), (1, 2)], ValueError),
        ([(0, Fraction(3, 2))], ValueError),
        ([(0, 1), (Fraction(0), 0)], ValueError),
        ([(True, 1)], TypeError),
        ([(1, True)], TypeError),
        ([(1.0, 1)], TypeError),
        ([(1, 1.0)], TypeError),
        ([(1,)], TypeError),
        ({"x": 1}, TypeError),
    ],
)
def test_invalid_distributions(name: str, law: object, error: type[Exception]) -> None:
    with pytest.raises(error):
        tools.TOOL_REGISTRY[name].call({"distribution": law})


def test_rational_and_distribution_limits() -> None:
    limits = MathSettings(max_rational_bits=4, max_enumerated_outcomes=2)
    with pytest.raises(tools.MathLimitError):
        tools.variance([(0, 0), (1, 0), (2, 1)], limits=limits)
    with pytest.raises(tools.MathLimitError):
        tools.complement_probability(Fraction(1, 16), limits=limits)
    with pytest.raises(tools.MathLimitError):
        tools.variance([(-8, Fraction(1, 2)), (8, Fraction(1, 2))], limits=limits)


def test_exact_root_beyond_float_range() -> None:
    magnitude = 2**1100
    root = tools.standard_deviation(
        [(-magnitude, Fraction(1, 2)), (magnitude, Fraction(1, 2))]
    )
    assert type(root) is Fraction and root == magnitude
