import json
from dataclasses import replace
from pathlib import Path

import pytest

from alea.agent import solve
from alea.agent.provider import MockProvider
from alea.config import load_settings
from alea.solution import (
    CURRICULUM_IDS,
    Approximation,
    Branch,
    Collection,
    Comparison,
    Curve,
    Distribution,
    Exceptional,
    Expression,
    Graph,
    Histogram,
    Interval,
    MassPlot,
    MathResult,
    Point,
    Quantity,
    Rational,
    Region,
    Solution,
    Statement,
    Table,
    Tree,
    solution_schema,
)

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})


def example() -> Solution:
    plan = {
        "status": "ready",
        "assumptions": [],
        "answer_ref": "mass",
        "steps": [
            {
                "id": "mass",
                "tool": "uniform_probability",
                "args": {"favorable": 7, "total": 19},
            }
        ],
    }
    return solve(
        "Seven marked among nineteen equally likely tokens.",
        SETTINGS,
        MockProvider((json.dumps(plan),)),
        include_knowledge=False,
    ).solution()


def test_contract_and_published_schema() -> None:
    solution = example()
    assert solution.steps[0].result == Quantity("probability", Rational(7, 19))
    assert solution.result == solution.steps[0].result
    assert solution.dumps() == Solution.loads(solution.dumps()).dumps()
    assert json.loads((ROOT / "docs/solution-v1.schema.json").read_text()) == (
        solution_schema()
    )
    assert CURRICULUM_IDS == {
        c["id"]
        for c in json.loads((ROOT / "docs/reference-curriculum.json").read_text())[
            "concepts"
        ]
    }


@pytest.mark.parametrize(
    "value",
    [
        Quantity("count", 2**80),
        Quantity("moment", Expression("math", "√2")),
        Quantity("scalar", Exceptional("undefined", "zero denominator")),
        Quantity("scalar", Exceptional("positive_infinity", "divergent series")),
        Quantity("density", Approximation("0.3333", "rounded", "0.0001")),
        Interval("interval", None, 3, False, True),
        Collection("set", ("a", 2)),
        Table("table", ("x", "n"), ((2, 4),)),
        Distribution("distribution", (Point(5, 1),)),
        Statement("decision", "true"),
    ],
)
def test_result_variants(value: MathResult) -> None:
    model = example()
    record = replace(
        model, result=value, steps=(replace(model.steps[0], result=value),)
    )
    assert Solution.loads(record.dumps()).result == value


def test_graph_contract() -> None:
    density = Curve("pdf", (Point(0, 1), Point(1, 1)))
    graphs: tuple[Graph, ...] = (
        density,
        Curve("cdf", (Point(0, 0), Point(1, 1))),
        MassPlot("pmf", Distribution("distribution", (Point(3, 1),))),
        Region("shaded_region", density, Interval("interval", 0, 1, True, True)),
        Tree("probability_tree", "root", (Branch("root", "leaf", 1),)),
        Histogram("histogram", (0, 1), (4,)),
        Curve("convergence", (Point(1, 0), Point(2, Rational(1, 2)))),
        Comparison("comparison", (density, density), ("A", "B")),
    )
    assert Solution.loads(replace(example(), graphs=graphs).dumps()).graphs == graphs
    with pytest.raises(ValueError):
        Tree("probability_tree", "root", (Branch("root", "leaf", Rational(1, 2)),))
    with pytest.raises(ValueError):
        Curve("cdf", (Point(1, 1), Point(2, 0)))
    with pytest.raises(ValueError):
        Distribution("distribution", (Point(0, 2),))


@pytest.mark.parametrize("bad", ["NaN", "Infinity", "-Infinity", "nonsense"])
def test_nonfinite_and_invalid_json(bad: str) -> None:
    with pytest.raises(ValueError):
        Approximation(bad, "rounded")
    with pytest.raises(ValueError):
        Solution.loads(example().dumps().replace('"attempts": 1', f'"attempts": {bad}'))


@pytest.mark.parametrize(
    "field,value",
    [
        ("schema_version", "2.0"),
        ("citations", ["missing"]),
        ("extensions", [0.9]),
        ("attempts", True),
        ("origin", "model"),
        ("verification", "unverified"),
    ],
)
def test_corrupt_contract(field: str, value: object) -> None:
    data = json.loads(example().dumps())
    data[field] = value
    with pytest.raises(ValueError):
        Solution.loads(json.dumps(data))


def test_missing_tool_and_forged_provider_claim() -> None:
    data = json.loads(example().dumps())
    data["resources"]["authorized_tools"] = []
    with pytest.raises(ValueError):
        Solution.loads(json.dumps(data))
    bad = json.dumps(
        {
            "status": "direct_answer",
            "message": "ok",
            "sources": [],
            "verification": "calculation_checked",
        }
    )
    answer = solve("test", SETTINGS, MockProvider((bad,) * 3), policy="experimental")
    assert answer.solution().status == "execution_failure"


@pytest.mark.parametrize(
    "status",
    ["ambiguous", "invalid_premises", "insufficient_information", "unsupported"],
)
def test_explicit_stop(status: str) -> None:
    raw = json.dumps({"status": status, "message": "A modeling premise needs review."})
    answer = solve("test", SETTINGS, MockProvider((raw,)))
    solution = answer.solution()
    assert solution.status == ("out_of_scope" if status == "unsupported" else status)
    assert solution.verification == "incomplete" and solution.issue


def test_partial_execution() -> None:
    plan = json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "answer_ref": "last",
            "steps": [
                {"id": "first", "tool": "factorial", "args": {"n": 2}},
                {"id": "last", "tool": "factorial", "args": {"n": -1}},
            ],
        }
    )
    answer = solve(
        "factorial", SETTINGS, MockProvider((plan,) * 3), include_knowledge=False
    )
    assert answer.solution().status == "partially_solved"
    assert answer.solution().result is None
