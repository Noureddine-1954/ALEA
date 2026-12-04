"""Independent finite enumeration and analytical checks for discrete laws."""

import json
import math
from collections import Counter
from dataclasses import replace
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path

import pytest

from alea import tools
from alea.agent import solve
from alea.agent.provider import MockProvider
from alea.config import load_settings
from alea.mathematics import discrete, probability
from alea.registry import discover_authorized_tools
from alea.settings import MathSettings
from alea.solution import Distribution, MassPlot, Point, Quantity, Rational, Solution

ROOT = Path(__file__).resolve().parents[1]


def test_induced_law_image_and_strict_event_probabilities() -> None:
    values = (-2, 1, 1, 4, 8)
    tickets = [0, 1, 1, 2, 3, 3]
    frequencies = Counter(values[i] for i in tickets)
    masses = tuple(F(tickets.count(i), len(tickets)) for i in range(len(values)))
    law = tools.induced_distribution(values, masses)
    assert law == tuple(
        (F(x), F(frequencies[x], len(tickets))) for x in sorted(set(values))
    )
    assert {x for x, p in law if p} == {-2, 1, 4}
    cdf = [tools.discrete_cdf(law, x) for x in range(-3, 10)]
    assert cdf == sorted(cdf)
    assert cdf[0] == 0 and cdf[-1] == 1
    samples = [values[i] for i in tickets]
    assert tools.discrete_interval(law, 1, 4, False, True) == F(
        sum(1 < x <= 4 for x in samples), len(samples)
    )
    assert tools.discrete_interval(law, 1, 1, True, False) == 0
    assert tools.discrete_pmf(law, 8) == 0


def test_affine_distribution_and_centered_moments_by_enumeration() -> None:
    population = [-3, -3, 0, 5]
    for scale, shift in ((-2, 3), (0, F(3, 2)), (1, -2)):
        law = tuple((x, F(n, len(population))) for x, n in Counter(population).items())
        transformed = tools.affine_distribution(law, scale, shift)
        group = [scale * x + shift for x in population]
        assert transformed == tuple(
            (x, F(group.count(x), len(group))) for x in sorted(set(group))
        )
        center = F(sum(group), len(group))
        var = sum((x - center) ** 2 for x in group) / len(group)
        assert tools.expectation(transformed) == center
        assert tools.variance(transformed) == var >= 0
        assert tools.variance(transformed) == scale**2 * tools.variance(law)
        for order in (0, 1, 2, 3, 4):
            expected = sum((x - center) ** order for x in group) / len(group)
            assert tools.discrete_centered_moment(transformed, order) == expected


@pytest.mark.parametrize(
    "name,args,error",
    [
        ("induced_distribution", {"values": (1,), "masses": (F(1, 2),)}, ValueError),
        ("induced_distribution", {"values": (1,), "masses": (1, 0)}, ValueError),
        ("induced_distribution", {"values": (1, 2), "masses": (-1, 2)}, ValueError),
        ("induced_distribution", {"values": (True,), "masses": (1,)}, TypeError),
        ("induced_distribution", {"values": (), "masses": ()}, ValueError),
        (
            "affine_distribution",
            {"distribution": ((0, 1), (0, 0)), "scale": 1, "shift": 0},
            ValueError,
        ),
        (
            "affine_distribution",
            {"distribution": ((0, 1),), "scale": 1.0, "shift": 0},
            TypeError,
        ),
        (
            "discrete_centered_moment",
            {"distribution": ((0, 1),), "order": -1},
            ValueError,
        ),
        (
            "discrete_centered_moment",
            {"distribution": ((0, 1),), "order": True},
            TypeError,
        ),
        ("poisson_cdf", {"k": 0, "rate": -1}, ValueError),
        ("poisson_survival", {"k": False, "rate": 1}, TypeError),
    ],
)
def test_invalid_discrete_inputs(
    name: str, args: dict[str, object], error: type[Exception]
) -> None:
    with pytest.raises(error):
        tools.TOOL_REGISTRY[name].call(args)


def _decimal_poisson(rate: int, start: int, stop: int) -> float:
    with localcontext() as ctx:
        ctx.prec = 70
        lam = Decimal(rate)
        total = sum(lam**i / Decimal(math.factorial(i)) for i in range(start, stop + 1))
        return float((-lam).exp() * total)


@pytest.mark.parametrize("rate,k", [(1, 0), (4, 3), (7, 10), (3, 30), (1000, 1050)])
def test_poisson_two_sides_against_decimal(rate: int, k: int) -> None:
    # Far beyond these rates the independent reference remainder is negligible.
    assert tools.poisson_cdf(k, rate) == pytest.approx(
        _decimal_poisson(rate, 0, k), rel=2e-9, abs=0
    )
    target = _decimal_poisson(
        rate, k + 1, max(k + 90, rate + 12 * math.isqrt(rate) + 100)
    )
    assert tools.poisson_survival(k, rate) == pytest.approx(target, rel=2e-9, abs=0)


def test_poisson_extremes_and_limits() -> None:
    assert tools.poisson_cdf(-1, 0) == 0 and tools.poisson_survival(-1, 0) == 1
    assert tools.poisson_cdf(0, 0) == 1 and tools.poisson_survival(0, 0) == 0
    assert tools.poisson_survival(0, F(1, 10**20)) == pytest.approx(
        1e-20, rel=2e-12, abs=0
    )
    assert tools.poisson_cdf(0, 700) == pytest.approx(math.exp(-700), rel=2e-12, abs=0)
    with pytest.raises(tools.MathLimitError, match="underflows"):
        tools.poisson_survival(500, 1)
    with pytest.raises(tools.MathLimitError, match="max_enumerated_outcomes"):
        tools.poisson_survival(100, 100, limits=MathSettings(max_enumerated_outcomes=1))


def test_discovered_law_composes_without_rag_and_serializes_as_distribution() -> None:
    discovered = discover_authorized_tools((probability, discrete))
    assert set(discovered) == {
        "induced_distribution",
        "affine_distribution",
        "discrete_centered_moment",
        "poisson_cdf",
        "poisson_survival",
    }
    settings = load_settings(ROOT / "config/default.toml", environ={})
    settings = replace(settings, rag=replace(settings.rag, max_candidate_tools=10))
    raw = json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "answer_ref": "moment",
            "steps": [
                {
                    "id": "law",
                    "tool": "induced_distribution",
                    "args": {
                        "values": [-1, 3],
                        "masses": [{"numerator": 1, "denominator": 2}] * 2,
                    },
                },
                {
                    "id": "affine",
                    "tool": "affine_distribution",
                    "args": {
                        "distribution": {"ref": "law"},
                        "scale": -2,
                        "shift": 1,
                    },
                },
                {
                    "id": "moment",
                    "tool": "discrete_centered_moment",
                    "args": {
                        "distribution": {"ref": "affine"},
                        "order": 2,
                    },
                },
            ],
        }
    )
    answer = solve(
        "Induce a finite distribution law, apply an affine transformation and "
        "find a centered moment.",
        settings,
        MockProvider((raw,)),
        registry=discovered,
        include_knowledge=False,
    )
    assert answer.status == "solved", answer.message
    solution = Solution.loads(answer.solution().dumps())
    assert solution.result == Quantity("moment", Rational(16, 1))
    assert solution.verification == "calculation_checked"
    assert solution.citations == ()
    law = solution.steps[1].result
    assert isinstance(law, Distribution)
    assert law.masses == (
        Point(Rational(-5, 1), Rational(1, 2)),
        Point(Rational(3, 1), Rational(1, 2)),
    )
    assert MassPlot("pmf", law).law == law
    assert solution.steps[-1].dependencies == ("affine",)
