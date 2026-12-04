"""Independent checks on explicit finite models and registered execution."""

import json
from fractions import Fraction as F
from itertools import product
from pathlib import Path

import pytest

from alea import tools
from alea.agent import solve
from alea.agent.provider import MockProvider
from alea.config import load_settings
from alea.mathematics import event_sets, events, finite_space
from alea.registry import TOOL_REGISTRY, discover_authorized_tools
from alea.settings import MathSettings
from alea.solution import Branch, Collection, Quantity, Rational, Solution, Tree

ROOT = Path(__file__).resolve().parents[1]


def test_set_operations_by_truth_table() -> None:
    space = tuple(range(3))
    for left, right in product(list(product((False, True), repeat=3)), repeat=2):
        a = tuple(i for i in space if left[i])
        b = tuple(i for i in space if right[i])
        union = tools.event_union(a, b)
        intersection = tools.event_intersection(a, b)
        assert union == tuple(i for i in space if left[i] or right[i])
        assert intersection == tuple(i for i in space if left[i] and right[i])
        assert tools.event_difference(a, b) == tuple(
            i for i in space if left[i] and not right[i]
        )
        assert tools.event_complement(space, a) == tuple(
            i for i in space if not left[i]
        )
        assert tools.event_cardinality(union) == len(a) + len(b) - len(intersection)
    assert tools.event_union((8, 1), (3,)) == (1, 3, 8)
    assert tools.event_intersection((1,), (2,)) == ()


@pytest.mark.parametrize(
    "name,args,error",
    [
        ("event_union", {"a": (1, 1), "b": ()}, ValueError),
        ("event_intersection", {"a": (True,), "b": ()}, TypeError),
        ("event_difference", {"a": (), "b": (-1,)}, ValueError),
        ("event_complement", {"universe": (1,), "event": (2,)}, ValueError),
        ("event_complement", {"universe": (), "event": ()}, ValueError),
        ("event_cardinality", {"event": "1"}, TypeError),
    ],
)
def test_invalid_set_arguments(
    name: str, args: dict[str, object], error: type[Exception]
) -> None:
    with pytest.raises(error):
        TOOL_REGISTRY[name].call(args)


def test_union_limit_applies_to_result() -> None:
    with pytest.raises(tools.MathLimitError):
        tools.event_union(
            (0, 1), (2, 3), limits=MathSettings(max_enumerated_outcomes=3)
        )


def test_weighted_measure_and_conditioning_against_counted_tickets() -> None:
    tickets = (0, 1, 1, 2, 2, 2)
    masses = (F(1, 6), F(1, 3), F(1, 2), F(0))
    measure = tools.finite_event_probability
    assert measure(masses, ()) == measure(masses, (3,)) == 0
    assert measure(masses, (0, 1, 2, 3)) == 1
    a, b, c = (0, 1), (1, 2), (0, 2)
    pa, pb, pc = (measure(masses, event) for event in (a, b, c))
    pab, pac, pbc = (measure(masses, pair) for pair in ((1,), (0,), (2,)))
    assert tools.inclusion_exclusion(pa, pb, pc, pab, pac, pbc, 0) == F(
        sum(t in a or t in b or t in c for t in tickets), len(tickets)
    )
    assert tools.conditional_probability(pab, pb) == F(
        sum(t in a and t in b for t in tickets), sum(t in b for t in tickets)
    )
    assert (
        tools.conditional_intersection(tools.conditional_probability(pab, pb), pb)
        == pab
    )
    assert not tools.is_independent(pa, pb, pab)
    with pytest.raises(ValueError):
        tools.conditional_probability(0, measure(masses, (3,)))
    with pytest.raises(ValueError):
        tools.is_independent(F(3, 4), F(3, 4), F(1, 4))
    with pytest.raises(ValueError):
        tools.inclusion_exclusion(F(1, 2), F(1, 2), F(1, 2), 0, 0, 0, 0)


@pytest.mark.parametrize(
    "masses,event,error",
    [
        ((), (), ValueError),
        ((F(1, 2),), (), ValueError),
        ((-1, 2), (), ValueError),
        ((1.0,), (), TypeError),
        ((1,), (1,), ValueError),
        ((1,), (0, 0), ValueError),
    ],
)
def test_invalid_finite_spaces(
    masses: object, event: object, error: type[Exception]
) -> None:
    with pytest.raises(error):
        TOOL_REGISTRY["finite_event_probability"].call(
            {"masses": masses, "event": event}
        )


def test_partition_total_and_posterior_against_legacy_branches() -> None:
    masses = (F(1, 10), F(2, 10), F(7, 10), F(0))
    cells = ((0, 1), (2,), (3,))
    evidence = (0, 2)
    weights = ((F(3, 10), F(1, 3)), (F(7, 10), 1), (0, 0))
    assert tools.partition_event_probability(masses, cells, evidence) == F(8, 10)
    assert tools.total_probability(weights) == F(8, 10)
    posterior = [
        tools.partition_posterior(masses, cells, evidence, i) for i in range(3)
    ]
    assert posterior == [F(1, 8), F(7, 8), F(0)]
    assert posterior == [tools.bayes(weights, i) for i in range(3)]
    assert sum(posterior) == 1
    assert tools.partition_event_probability(masses, cells, ()) == 0
    for null_evidence in ((), (3,)):
        with pytest.raises(ValueError):
            tools.partition_posterior(masses, cells, null_evidence, 0)
    with pytest.raises(ValueError):
        tools.partition_posterior(masses, cells, evidence, 3)


@pytest.mark.parametrize("cells", [((0,),), ((0, 1), (1,)), ((0, 1), ()), ((0, 2),)])
def test_invalid_partitions_include_omitted_null_outcomes(
    cells: tuple[tuple[int, ...], ...],
) -> None:
    with pytest.raises(ValueError):
        tools.partition_event_probability((1, 0), cells, (0,))
    with pytest.raises(ValueError):
        tools.total_probability(((F(1, 2), 1),))


def test_independence_pairwise_vs_mutual_and_disjointness() -> None:
    independent = tools.finite_event_independence
    weights = (F(1, 4),) * 4
    # Fair bits X,Y and their equality indicator over the four ordered pairs.
    family = ((0, 1), (0, 2), (0, 3))
    assert independent(weights, family, mutual=False)
    assert not independent(weights, family, mutual=True)
    assert not independent(weights, ((0,), (1,)), mutual=False)
    assert independent(weights, ((0, 1), (0, 2), (), (0, 1, 2, 3)), mutual=True)
    # Four positive rows are available, but a required pattern is absent.
    assert not independent(weights, ((0, 1), (0, 1)), mutual=True)
    # All four patterns occur, but their masses do not factor.
    assert not independent((F(2, 5), F(1, 10), F(1, 10), F(2, 5)), family[:2], True)
    with pytest.raises(ValueError):
        independent(weights, ((0,), (4,)), True)


def test_tree_conditional_edges_and_joint_leaves() -> None:
    tree = tools.rooted_tree_event_probability
    parents = (0, 0, 1, 1, 2, 2)
    masses = (F(2, 3), F(1, 3), F(1, 4), F(3, 4), F(1, 2), F(1, 2))
    assert tree(parents, masses, (3, 5)) == F(1, 3)
    assert tree(parents, masses, (3, 4, 5, 6)) == 1
    assert tree(parents, masses, ()) == 0
    assert tree((), (), (0,)) == 1
    assert tree((0, 0, 2), (1, 0, 1), (3,)) == 0
    assert tools.tree_path_probability((F(2, 3), F(1, 4))) == F(1, 6)


@pytest.mark.parametrize(
    "parents,masses,leaves",
    [
        ((0,), (), (1,)),
        ((1,), (1,), (1,)),
        ((0,), (F(1, 2),), (1,)),
        ((0, 0), (1, 1), (2,)),
        ((0,), (-1,), (1,)),
        ((0,), (1,), (0,)),
        ((0,), (1,), (1, 1)),
        ((0,), (1,), (2,)),
    ],
)
def test_malformed_trees(
    parents: tuple[int, ...], masses: tuple[int | F, ...], leaves: tuple[int, ...]
) -> None:
    with pytest.raises(ValueError):
        tools.rooted_tree_event_probability(parents, masses, leaves)


def test_discovery_and_exact_composition_without_rag() -> None:
    registry = discover_authorized_tools((event_sets, events, finite_space))
    assert len(registry) == 10
    raw = json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "steps": [
                {
                    "id": "common",
                    "tool": "event_intersection",
                    "args": {
                        "a": [0, 1],
                        "b": [1, 2],
                    },
                },
                {
                    "id": "mass",
                    "tool": "finite_event_probability",
                    "args": {
                        "event": {"ref": "common"},
                        "masses": [{"numerator": 1, "denominator": 3}] * 3,
                    },
                },
            ],
            "answer_ref": "mass",
        }
    )
    settings = load_settings(ROOT / "config/default.toml", environ={})
    answer = solve(
        "Find the finite weighted probability of an intersection of event sets.",
        settings,
        MockProvider((raw,)),
        registry=registry,
        include_knowledge=False,
    )
    solution = Solution.loads(answer.solution().dumps())
    assert solution.verification == "calculation_checked"
    assert solution.steps[0].result == Collection("set", (1,))
    assert solution.steps[1].dependencies == ("common",)
    assert solution.result == Quantity("probability", Rational(1, 3))
    assert solution.citations == ()
    assert set(solution.concepts) == {"PROB-SET-OPS-001", "PROB-SPACE-001"}
    assert solution.graphs == ()
    assert solution.steps[0].version == registry["event_intersection"].version


def test_tree_plan_records_graph_compatible_branch_data() -> None:
    raw = json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "steps": [
                {
                    "id": "leaf",
                    "tool": "rooted_tree_event_probability",
                    "args": {
                        "parents": [0, 0],
                        "conditional_masses": [
                            {"numerator": 1, "denominator": 4},
                            {"numerator": 3, "denominator": 4},
                        ],
                        "leaves": [2],
                    },
                }
            ],
            "answer_ref": "leaf",
        }
    )
    settings = load_settings(ROOT / "config/default.toml", environ={})
    answer = solve(
        "Calculate the rooted tree probability of a leaf.",
        settings,
        MockProvider((raw,)),
        registry=discover_authorized_tools((events,)),
        include_knowledge=False,
    )
    solution = Solution.loads(answer.solution().dumps())
    args = solution.steps[0].parameters
    assert args is not None
    params = {parameter.name: parameter.value for parameter in args}
    parents, masses = params["parents"], params["conditional_masses"]
    assert isinstance(parents, tuple) and isinstance(masses, tuple)
    branches = []
    for i, (parent, mass) in enumerate(zip(parents, masses, strict=True), 1):
        assert isinstance(mass.value, Rational)
        branches.append(Branch(str(parent.value), str(i), mass.value))
    graph = Tree("probability_tree", "0", tuple(branches))
    assert graph.branches[1].conditional_mass == Rational(3, 4)
    assert solution.result == Quantity("probability", Rational(3, 4))
