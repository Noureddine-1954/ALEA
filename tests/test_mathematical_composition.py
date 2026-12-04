"""Independent cross-chapter checks of plans, constraints and solution outputs."""

import json
import math
from collections.abc import Sequence
from dataclasses import replace
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path

import pytest

from alea.agent import Answer, solve
from alea.agent.provider import MockProvider
from alea.config import load_settings
from alea.registry import TOOL_REGISTRY, ToolRegistry
from alea.solution import Approximation, Distribution, Quantity, Rational, Solution

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})
Step = dict[str, object]


def step(key: str, tool: str, **args: object) -> Step:
    return {"id": key, "tool": tool, "args": args}


def ref(key: str, *indices: int) -> dict[str, object]:
    return {"ref": key, "path": indices} if indices else {"ref": key}


def rat(n: int, d: int) -> dict[str, int]:
    return {"numerator": n, "denominator": d}


def run(
    steps: Sequence[Step],
    *,
    conditions: Sequence[dict[str, str]] = (),
    final: str | None = None,
) -> Answer:
    catalog = {str(s["tool"]): TOOL_REGISTRY[str(s["tool"])] for s in steps}
    plan = json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "steps": steps,
            "answer_ref": final or steps[-1]["id"],
            "conditions": conditions,
        }
    )
    settings = replace(SETTINGS, agent=replace(SETTINGS.agent, max_retries=0))
    return solve(
        "Compose the named finite probability, distribution or arithmetic operations.",
        settings,
        MockProvider((plan,)),
        registry=ToolRegistry(catalog),
        include_knowledge=False,
    )


def round_trip(answer: Answer) -> Solution:
    assert answer.status == "solved", answer.message
    result = Solution.loads(answer.solution().dumps())
    assert result.interpretation == "unverified"
    assert result.verification == "calculation_checked"
    assert not result.retrieved
    return result


def condition(key: str, premise: str, value: str) -> dict[str, str]:
    return {"step": key, "premise": premise, "value": value}


def test_combinations_to_hypergeometric_event_probability() -> None:
    solution = round_trip(
        run(
            [
                step("red_pairs", "combination", n=4, k=2),
                step("blue_single", "combination", n=5, k=1),
                step(
                    "favorable",
                    "count_product",
                    choices=[ref("red_pairs"), ref("blue_single")],
                ),
                step("total", "combination", n=9, k=3),
                step(
                    "event",
                    "uniform_probability",
                    favorable=ref("favorable"),
                    total=ref("total"),
                ),
            ],
            conditions=[condition("event", "result_kind", "probability")],
        )
    )
    samples = list(combinations(range(9), 3))
    reference = F(
        sum(sum(i < 4 for i in sample) == 2 for sample in samples), len(samples)
    )
    assert solution.result == Quantity(
        "probability", Rational(*reference.as_integer_ratio())
    )
    assert solution.steps[-1].dependencies == ("favorable", "total")


def test_tree_and_conditional_mass_feed_bayes() -> None:
    solution = round_trip(
        run(
            [
                step(
                    "joint",
                    "rooted_tree_event_probability",
                    parents=[0, 0, 1, 1, 2, 2],
                    conditional_masses=[
                        rat(1, 4),
                        rat(3, 4),
                        rat(2, 3),
                        rat(1, 3),
                        rat(1, 3),
                        rat(2, 3),
                    ],
                    leaves=[3],
                ),
                step(
                    "likelihood",
                    "conditional_probability",
                    p_ab=ref("joint"),
                    p_b=rat(1, 4),
                ),
                step(
                    "posterior",
                    "bayes",
                    partition=[[rat(1, 4), ref("likelihood")], [rat(3, 4), rat(1, 3)]],
                    index=0,
                ),
            ]
        )
    )
    # Among twelve equal tickets the first group gives two evidence tickets
    # and the other group three evidence tickets.
    assert solution.result == Quantity("probability", Rational(2, 5))


@pytest.mark.parametrize(
    "rewards,masses,fee,scale",
    [
        ((0, 4, 9), (F(1, 2), F(1, 3), F(1, 6)), F(3, 2), 1),
        ((-2, 3, 3), (F(1, 5), F(1, 5), F(3, 5)), F(1, 4), 2),
        ((5, 0, 1), (F(0), F(1, 2), F(1, 2)), F(3), 0),
    ],
)
def test_net_gain_with_affine_reward_and_shared_law(
    rewards: tuple[int, ...], masses: tuple[F, ...], fee: F, scale: int
) -> None:
    solution = round_trip(
        run(
            [
                step(
                    "payoffs",
                    "induced_distribution",
                    values=rewards,
                    masses=[rat(*p.as_integer_ratio()) for p in masses],
                ),
                step("offset", "subtract", a=0, b=rat(*fee.as_integer_ratio())),
                step(
                    "profit",
                    "affine_distribution",
                    distribution=ref("payoffs"),
                    scale=scale,
                    shift=ref("offset"),
                ),
                step("mean", "expectation", distribution=ref("profit")),
                step("variance", "variance", distribution=ref("profit")),
                step("reported", "add", a=ref("mean"), b=0),
            ]
        )
    )
    values = [scale * value - fee for value in rewards]
    mean = sum((p * x for p, x in zip(masses, values, strict=True)), F(0))
    variance = sum(
        (p * (x - mean) ** 2 for p, x in zip(masses, values, strict=True)), F(0)
    )
    assert solution.steps[4].result == Quantity(
        "moment", Rational(*variance.as_integer_ratio())
    )
    assert solution.result == Quantity("scalar", Rational(*mean.as_integer_ratio()))
    assert isinstance(solution.steps[2].result, Distribution)
    assert (
        solution.steps[3].dependencies == solution.steps[4].dependencies == ("profit",)
    )


def test_outcome_dependent_costs_and_individual_law_fields() -> None:
    solution = round_trip(
        run(
            [
                step("loss", "subtract", a=1, b=5),
                step("win", "subtract", a=8, b=1),
                step(
                    "law",
                    "induced_distribution",
                    values=[ref("loss"), ref("win")],
                    masses=[rat(3, 4), rat(1, 4)],
                ),
                step("nonloss", "complement_probability", p=ref("law", 0, 1)),
                step("average", "expectation", distribution=ref("law")),
            ]
        )
    )
    assert solution.result == Quantity("moment", Rational(-5, 4))
    assert solution.steps[3].result == Quantity("probability", Rational(1, 4))
    assert any("law[0][1]" in note for note in solution.limitations)


def test_normal_quantile_round_trip_and_approximate_rational_provenance() -> None:
    solution = round_trip(
        run(
            [
                step("quantile", "normal_quantile", p=rat(9, 10), mean=0, sigma=1),
                step(
                    "cdf",
                    "normal_cdf",
                    x={"ref": "quantile", "as": "binary_fraction"},
                    mean=0,
                    sigma=1,
                ),
                step(
                    "recheck",
                    "complement_probability",
                    p={"ref": "cdf", "as": "binary_fraction"},
                ),
                step("propagated", "multiply", a=ref("recheck"), b=2),
            ]
        )
    )
    assert isinstance(solution.result, Quantity)
    assert isinstance(solution.result.value, Approximation)
    assert float(solution.result.value.decimal) == pytest.approx(0.2, abs=1e-14)
    assert any("binary_fraction" in item for item in solution.limitations)
    assert any(
        "propagated depends on approximate input" in item
        for item in solution.limitations
    )


def test_exact_density_interval_moment_and_normal_tail() -> None:
    solution = round_trip(
        run(
            [
                step(
                    "normalizer",
                    "density_normalization_constant",
                    pieces=[[0, 1, 0, 1]],
                ),
                step(
                    "area",
                    "piecewise_density_interval",
                    lower=0,
                    upper=rat(1, 2),
                    pieces=[[0, 1, 0, ref("normalizer")]],
                ),
                step(
                    "moment",
                    "piecewise_density_moment",
                    order=2,
                    centered=False,
                    pieces=[[0, 1, 0, ref("normalizer")]],
                ),
                step("z", "normal_standardize", x=3, mean=1, sigma=2),
                step("tail", "normal_survival", x=ref("z"), mean=0, sigma=1),
            ]
        )
    )
    assert solution.steps[1].result == Quantity("probability", Rational(1, 4))
    assert solution.steps[2].result == Quantity("moment", Rational(1, 2))
    assert isinstance(solution.result, Quantity)
    assert isinstance(solution.result.value, Approximation)
    assert float(solution.result.value.decimal) == pytest.approx(math.erfc(2**-0.5) / 2)


@pytest.mark.parametrize(
    "steps,assertions,match",
    [
        (
            [step("calc", "binomial_pmf", k=1, n=3, p=rat(1, 2))],
            [condition("calc", "sampling", "without_replacement")],
            "model consistency",
        ),
        (
            [step("calc", "geometric_pmf", k=1, p=rat(1, 2))],
            [condition("calc", "geometric_counts", "failures")],
            "model consistency",
        ),
        (
            [step("calc", "uniform_pdf", x=1, a=0, b=2)],
            [condition("calc", "result_kind", "probability")],
            "model consistency",
        ),
        (
            [step("calc", "normal_survival", x=1, mean=0, sigma=1)],
            [condition("calc", "event_bound", "at_most")],
            "model consistency",
        ),
        (
            [step("calc", "independent_intersection", p_a=rat(1, 2), p_b=rat(1, 2))],
            [condition("calc", "independence", "dependent")],
            "model consistency",
        ),
        (
            [
                step("scale", "exponential_mean", rate=2),
                step("cdf", "exponential_cdf", x=1, rate=ref("scale")),
            ],
            [],
            "received scale",
        ),
        (
            [
                step("var", "normal_variance", sigma=2),
                step("cdf", "normal_cdf", x=1, mean=0, sigma=ref("var")),
            ],
            [],
            "received variance",
        ),
        (
            [
                step("height", "uniform_pdf", x=1, a=0, b=2),
                step("mass", "complement_probability", p=ref("height")),
            ],
            [],
            "received density",
        ),
        (
            [
                step(
                    "bad", "hypergeometric_pmf", population=3, successes=2, draws=4, k=1
                )
            ],
            [],
            "feasible",
        ),
        ([step("bad", "conditional_probability", p_ab=0, p_b=0)], [], "P(B) > 0"),
        (
            [
                step("first", "factorial", n=ref("second")),
                step("second", "factorial", n=ref("first")),
            ],
            [],
            "forward reference",
        ),
        (
            [
                step("law", "induced_distribution", values=[1], masses=[1]),
                step("bad", "add", a=ref("law", 0, 2), b=0),
            ],
            [],
            "tuple shape",
        ),
        (
            [
                step("law", "induced_distribution", values=[1], masses=[1]),
                step("bad", "add", a=ref("law", 1, 0), b=0),
            ],
            [],
            "outside the result",
        ),
        (
            [
                step("q", "normal_quantile", p=rat(3, 4), mean=0, sigma=1),
                step("bad", "normal_cdf", x=ref("q"), mean=0, sigma=1),
            ],
            [],
            "Incompatible",
        ),
    ],
)
def test_invalid_math_or_dependencies(
    steps: list[Step],
    assertions: list[dict[str, str]],
    match: str,
) -> None:
    answer = run(steps, conditions=assertions)
    assert answer.status == "validation_failed"
    assert match in answer.message
    assert answer.solution().verification == "incomplete"
    assert answer.solution().result is None
    if match == "outside the result":
        assert answer.solution().status == "partially_solved"
    if "model consistency" in answer.message:
        assert not answer.trace
