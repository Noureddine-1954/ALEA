"""Independent analytical and numerical checks for continuous stage tools."""

import json
import math
from fractions import Fraction as F
from pathlib import Path

import pytest

from alea import tools
from alea.agent import solve
from alea.agent.provider import MockProvider
from alea.config import load_settings
from alea.mathematics import continuous, density
from alea.registry import ToolRegistry, discover_authorized_tools
from alea.settings import MathSettings
from alea.solution import Approximation, Curve, Point, Quantity, Rational, Solution

ROOT = Path(__file__).resolve().parents[1]


def test_piecewise_analytical_integrals_and_representative_endpoints() -> None:
    # f(x) = x²/2 on [0,1], and (3-x)*5/3 on [2,3].
    pieces = ((0, 1, 0, 0, F(1, 2)), (2, 3, F(5, 3), 0))
    assert tools.density_normalization_constant(pieces) == 1
    assert tools.piecewise_density_pdf(pieces, F(1, 2)) == F(1, 8)
    assert tools.piecewise_density_pdf(pieces, F(5, 2)) == F(5, 6)
    assert tools.piecewise_density_pdf(pieces, 1) == 0
    assert tools.piecewise_density_pdf(pieces, 2) == F(5, 3)
    assert tools.piecewise_density_pdf(pieces, 3) == 0
    assert tools.piecewise_density_cdf(pieces, -5) == 0
    assert tools.piecewise_density_cdf(pieces, F(3, 2)) == F(1, 6)
    assert tools.piecewise_density_cdf(pieces, 8) == 1
    # Antiderivatives x³/6 and 5x−5x²/6 on the two pieces.
    assert tools.piecewise_density_interval(pieces, F(1, 2), F(5, 2)) == (
        (1 - F(1, 2) ** 3) / 6
        + (5 * F(5, 2) - F(5, 6) * F(5, 2) ** 2)
        - (10 - F(5, 6) * 4)
    )
    assert tools.piecewise_density_interval(pieces, 2, 2) == 0


def test_piecewise_normalization_and_moments_analytically() -> None:
    assert tools.density_normalization_constant(((0, 1, 0, 0, 1),)) == 3
    # 3x² on [0,1] has raw moment 3/(r+3).
    law = ((0, 1, 0, 0, 3),)
    for r in range(7):
        assert tools.piecewise_density_moment(law, r, False) == F(3, r + 3)
    assert tools.piecewise_density_moment(law, 1, True) == 0
    assert tools.piecewise_density_moment(law, 2, True) == F(3, 5) - F(3, 4) ** 2
    # Shift and rescale a uniform law on [0,1] to [-3,-1].
    uniform = ((-3, -1, F(1, 2)),)
    assert tools.piecewise_density_moment(uniform, 1, False) == -2
    assert tools.piecewise_density_moment(uniform, 2, True) == F(1, 3)


@pytest.mark.parametrize(
    "rows",
    [
        (),
        ((0, 0, 1),),
        ((0, 1, -1, 3),),
        ((0, 1, 0),),
        ((0, 2, 1), (1, 3, 1)),
        ((0, 1),),
    ],
)
def test_invalid_density_shapes(rows: tuple[tuple[int, ...], ...]) -> None:
    with pytest.raises(ValueError):
        tools.density_normalization_constant(rows)


def test_density_domain_and_operation_budget() -> None:
    with pytest.raises(ValueError, match="integral must equal one"):
        tools.piecewise_density_cdf(((0, 1, 2),), -1)
    with pytest.raises(TypeError):
        tools.piecewise_density_pdf(((0, 1, True),), 0)
    with pytest.raises(ValueError):
        tools.piecewise_density_interval(((0, 1, 1),), 1, 0)
    with pytest.raises(TypeError):
        tools.TOOL_REGISTRY["piecewise_density_moment"].call(
            {"pieces": ((0, 1, 1),), "order": 2, "centered": 1}
        )
    limits = MathSettings(max_enumerated_outcomes=10)
    law = ((0, 1, 1, 1, 1, 1, 1, 1),)
    with pytest.raises(tools.MathLimitError, match="operation budget"):
        tools.piecewise_density_interval(law, F(1, 4), F(1, 2), limits=limits)
    with pytest.raises(tools.MathLimitError, match="operation budget"):
        tools.piecewise_density_moment(law, 3, False, limits=limits)


def test_uniform_quantiles_and_survival() -> None:
    for p in (F(0), F(1, 3), F(3, 4), F(1)):
        quantile = tools.uniform_quantile(p, -2, 4)
        assert quantile == 6 * p - 2
        assert tools.uniform_survival(quantile, -2, 4) == 1 - p
    assert tools.uniform_survival(-10, 0, 1) == 1
    assert tools.uniform_survival(20, 0, 1) == 0
    with pytest.raises(ValueError):
        tools.uniform_quantile(F(3, 2), 0, 1)
    with pytest.raises(ValueError):
        tools.uniform_survival(0, 2, 2)


def test_exponential_tails_memorylessness_and_quantiles() -> None:
    tail = tools.exponential_survival(50, 2)
    assert tail == pytest.approx(math.exp(-100), rel=1e-14, abs=0)
    assert tools.exponential_survival(1, 2) / tools.exponential_survival(
        F(1, 2), 2
    ) == pytest.approx(math.exp(-1), rel=1e-14)
    assert tools.exponential_survival(-1, 2) == 1
    assert tools.exponential_quantile(F(1, 2), 2) == pytest.approx(math.log(2) / 2)
    assert tools.exponential_quantile(F(1) - F(1, 10**80), 2) == pytest.approx(
        40 * math.log(10)
    )
    assert tools.exponential_quantile(F(1, 10**500), F(1, 10**501)) == 10
    assert tools.exponential_quantile(0, 1) == 0
    with pytest.raises(ValueError, match="infinite"):
        tools.exponential_quantile(1, 1)
    with pytest.raises(ValueError):
        tools.exponential_survival(0, 0)
    with pytest.raises(tools.MathLimitError, match="underflows"):
        tools.exponential_survival(800, 1)


def _normal_tail_midpoint(z: float) -> float:
    # Independent midpoint integration; at z>=0.5 the omitted mass beyond z+15
    # is negligible relative to these test integrals.
    n = 120_000
    width = 15 / n
    return width * math.fsum(
        math.exp(-((z + (i + 0.5) * width) ** 2) / 2) / math.sqrt(2 * math.pi)
        for i in range(n)
    )


def test_normal_standardization_extreme_tails_and_quantiles() -> None:
    assert tools.normal_standardize(10, 1, 3) == 3
    assert tools.normal_survival(19, 1, 2) == pytest.approx(
        _normal_tail_midpoint(9), rel=1e-7, abs=0
    )
    assert tools.normal_survival(0, 0, 1) == 0.5
    for p in (F(1, 10), F(1, 10**25)):
        right = tools.normal_quantile(1 - p, 0, 1)
        assert right == -tools.normal_quantile(p, 0, 1)
        assert _normal_tail_midpoint(right) == pytest.approx(float(p), rel=1e-7, abs=0)
    assert tools.normal_quantile(F(1, 2), 5, 12) == 5
    tiny = F(1, 10**400)
    assert tools.normal_quantile(F(1, 2) + tiny, 0, 10**400) == pytest.approx(
        math.sqrt(2 * math.pi)
    )
    with pytest.raises(tools.MathLimitError, match="underflows"):
        tools.normal_survival(50, 0, 1)
    with pytest.raises(tools.MathLimitError, match="range"):
        tools.normal_quantile(tiny, 0, 1)
    with pytest.raises(ValueError, match="infinite"):
        tools.normal_quantile(0, 0, 1)
    with pytest.raises(ValueError):
        tools.normal_standardize(2, 0, -1)


def test_discovery_composition_and_round_trip_without_rag() -> None:
    registry = discover_authorized_tools((density, continuous))
    assert len(registry) == 12
    settings = load_settings(ROOT / "config/default.toml", environ={})
    chosen = ToolRegistry(
        {
            name: registry[name]
            for name in (
                "density_normalization_constant",
                "piecewise_density_cdf",
                "normal_standardize",
                "normal_survival",
            )
        }
    )
    cases = (
        (
            [
                {
                    "id": "factor",
                    "tool": "density_normalization_constant",
                    "args": {
                        "pieces": [[0, 2, 1]],
                    },
                },
                {
                    "id": "area",
                    "tool": "piecewise_density_cdf",
                    "args": {
                        "pieces": [[0, 2, {"ref": "factor"}]],
                        "x": 1,
                    },
                },
            ],
            Quantity("probability", Rational(1, 2)),
        ),
        (
            [
                {
                    "id": "z",
                    "tool": "normal_standardize",
                    "args": {
                        "x": 2,
                        "mean": 1,
                        "sigma": 2,
                    },
                },
                {
                    "id": "tail",
                    "tool": "normal_survival",
                    "args": {
                        "x": {"ref": "z"},
                        "mean": 0,
                        "sigma": 1,
                    },
                },
            ],
            None,
        ),
    )
    for steps, expected in cases:
        raw = json.dumps(
            {
                "status": "ready",
                "assumptions": [],
                "steps": steps,
                "answer_ref": steps[-1]["id"],
            }
        )
        answer = solve(
            "Find a piecewise density CDF or a standardized normal upper tail.",
            settings,
            MockProvider((raw,)),
            registry=chosen,
            include_knowledge=False,
        )
        assert answer.status == "solved", answer.message
        solution = Solution.loads(answer.solution().dumps())
        if expected is None:
            assert isinstance(solution.result, Quantity)
            assert isinstance(solution.result.value, Approximation)
            assert float(solution.result.value.decimal) == pytest.approx(
                _normal_tail_midpoint(0.5), rel=1e-7
            )
        else:
            assert solution.result == expected
        assert solution.verification == "calculation_checked"
        assert solution.steps[-1].dependencies == (steps[0]["id"],)
        assert not solution.citations
    points = tuple(Point(x, Rational(1, 2)) for x in (0, 1))
    assert Curve("pdf", points).points == points
