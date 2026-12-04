"""Probability identities for events and finite partitions."""

from collections.abc import Sequence
from fractions import Fraction

from alea.mathematics.arithmetic import sum_exact
from alea.mathematics.event_sets import outcome_set
from alea.mathematics.tooling import authorized_tool
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    check_count,
    check_size,
    probability,
    rational,
)
from alea.settings import MathSettings

Partition = Sequence[tuple[Exact, Exact]]


def _pair(
    p_a: Exact, p_b: Exact, p_ab: Exact, limits: MathSettings
) -> tuple[Fraction, Fraction, Fraction]:
    a, b, ab = (probability(p, limits) for p in (p_a, p_b, p_ab))
    if not max(Fraction(0), a + b - 1) <= ab <= min(a, b):
        raise ValueError("Intersection is incompatible with the marginals")
    return a, b, ab


def union_probability(
    p_a: Exact, p_b: Exact, p_ab: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return P(A ∪ B) from both marginals and their shared intersection."""
    a, b, ab = _pair(p_a, p_b, p_ab, limits)
    return rational(a + b - ab, limits)


def inclusion_exclusion(
    p_a: Exact,
    p_b: Exact,
    p_c: Exact,
    p_ab: Exact,
    p_ac: Exact,
    p_bc: Exact,
    p_abc: Exact,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Return the union of three events from their mutually consistent overlaps."""
    a, b, ab = _pair(p_a, p_b, p_ab, limits)
    c = probability(p_c, limits)
    ac, bc, abc = (probability(p, limits) for p in (p_ac, p_bc, p_abc))
    union = a + b + c - ab - ac - bc + abc
    atoms = (
        abc,
        ab - abc,
        ac - abc,
        bc - abc,
        a - ab - ac + abc,
        b - ab - bc + abc,
        c - ac - bc + abc,
        1 - union,
    )
    if any(mass < 0 for mass in atoms):
        raise ValueError("Intersections imply a negative atom in the event partition")
    return rational(union, limits)


def conditional_probability(
    p_ab: Exact, p_b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return P(A|B) given P(A ∩ B) and the positive marginal P(B)."""
    joint, given = probability(p_ab, limits), probability(p_b, limits)
    if given == 0 or joint > given:
        raise ValueError("Require 0 <= P(A ∩ B) <= P(B) and P(B) > 0")
    return rational(joint / given, limits)


def conditional_intersection(
    p_a_given_b: Exact, p_b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Return P(A ∩ B) from a positive conditioning event and its conditional."""
    conditional = probability(p_a_given_b, limits)
    given = probability(p_b, limits)
    if given == 0:
        raise ValueError("A conditional probability requires a positive marginal")
    return rational(conditional * given, limits)


def independent_intersection(
    p_a: Exact, p_b: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Multiply probabilities when the events are known to be independent."""
    return rational(probability(p_a, limits) * probability(p_b, limits), limits)


def is_independent(
    p_a: Exact, p_b: Exact, p_ab: Exact, *, limits: MathSettings = DEFAULT_LIMITS
) -> bool:
    """Decide exact independence from feasible marginals and joint probability."""
    a, b, ab = _pair(p_a, p_b, p_ab, limits)
    return a * b == ab


def _partition_weights(partition: Partition, limits: MathSettings) -> list[Fraction]:
    check_size(partition, limits)
    priors: list[Fraction] = []
    weights: list[Fraction] = []
    for row in partition:
        if not isinstance(row, tuple) or len(row) != 2:
            raise TypeError("Expected (prior, likelihood) pairs")
        prior, likelihood = (probability(p, limits) for p in row)
        priors.append(prior)
        weights.append(rational(prior * likelihood, limits))
    if sum_exact(priors, limits=limits) != 1:
        raise ValueError("Partition priors must sum to one")
    return weights


def total_probability(
    partition: Partition, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Weight likelihoods on a stated partition; labels are unavailable here.

    A zero prior contributes zero under any supplied placeholder in [0, 1].
    This does not define a conditional probability given a null event.
    """
    return sum_exact(_partition_weights(partition, limits), limits=limits)


def bayes(
    partition: Partition, index: int, *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Update the prior at the zero-based index given a positive evidence mass."""
    check_count(index, limits)
    weights = _partition_weights(partition, limits)
    if index >= len(weights):
        raise ValueError("Index outside the partition")
    return conditional_probability(
        weights[index], sum_exact(weights, limits=limits), limits=limits
    )


def tree_path_probability(
    branches: Sequence[Exact], *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Multiply conditional probabilities along a single probability-tree path."""
    check_size(branches, limits)
    result = Fraction(1)
    for branch in branches:
        result = rational(result * probability(branch, limits), limits)
    return result


def tree_event_probability(
    paths: Sequence[Exact], *, limits: MathSettings = DEFAULT_LIMITS
) -> Fraction:
    """Sum the probabilities of mutually exclusive paths to the same event."""
    check_size(paths, limits)
    return probability(
        sum_exact(tuple(probability(p, limits) for p in paths), limits=limits), limits
    )


@authorized_tool(
    description="Calculate an event probability from selected leaves of a rooted tree.",
    formula="P(E) = Σ_{leaf∈E} ∏_{edge on path} p(edge | prefix)",
    applicability=(
        "Root is node 0. Node i>0 has one earlier parent and one conditional mass. "
        "Each sibling group sums to one. Select distinct terminal node labels."
    ),
    bounds=("max_count_input", "max_enumerated_outcomes", "max_rational_bits"),
    source="COND-TREE-001",
    result_kind="probability",
    example_result=Fraction(1, 4),
    parents=(0, 0, 1, 1),
    conditional_masses=(Fraction(1, 2),) * 4,
    leaves=(3,),
)
def rooted_tree_event_probability(
    parents: Sequence[int],
    conditional_masses: Sequence[Exact],
    leaves: Sequence[int],
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Validate topology and sibling totals, then sum selected leaves’ joint masses."""
    check_size(parents, limits)
    check_size(conditional_masses, limits)
    if len(parents) != len(conditional_masses):
        raise ValueError("Expected one conditional mass per parent entry")
    check_count(len(parents), limits)
    selected = outcome_set(leaves, limits)
    joint = [Fraction(1)]
    sibling_totals: dict[int, Fraction] = {}
    for node, (parent, mass) in enumerate(
        zip(parents, conditional_masses, strict=True), 1
    ):
        check_count(parent, limits)
        if parent >= node:
            raise ValueError("A parent must precede its child")
        conditional = probability(mass, limits)
        total = sibling_totals.get(parent, Fraction()) + conditional
        sibling_totals[parent] = probability(total, limits)
        joint.append(rational(joint[parent] * conditional, limits))
    if any(total != 1 for total in sibling_totals.values()):
        raise ValueError("Sibling conditional masses must sum to one")
    if any(leaf >= len(joint) or leaf in sibling_totals for leaf in selected):
        raise ValueError("Selected labels must be terminal nodes")
    return tree_event_probability(
        tuple(joint[leaf] for leaf in selected), limits=limits
    )
