"""Exact operations on explicit finite sample spaces."""

from collections.abc import Sequence
from fractions import Fraction
from itertools import combinations

from alea.mathematics.arithmetic import sum_exact
from alea.mathematics.event_sets import outcome_set
from alea.mathematics.events import conditional_probability, is_independent
from alea.mathematics.tooling import LimitName, authorized_tool
from alea.mathematics.validation import (
    DEFAULT_LIMITS,
    Exact,
    check_count,
    check_size,
    probability,
    rational,
)
from alea.settings import MathSettings

_BOUNDS: tuple[LimitName, ...] = (
    "max_count_input",
    "max_enumerated_outcomes",
    "max_rational_bits",
)
_SPACE = "Outcome labels are zero-based indices into a normalized exact mass vector."


def normalized_masses(
    masses: Sequence[Exact], limits: MathSettings
) -> tuple[Fraction, ...]:
    """Validate a normalized finite vector of elementary outcome masses."""
    check_size(masses, limits)
    values = tuple(probability(mass, limits) for mass in masses)
    if sum_exact(values, limits=limits) != 1:
        raise ValueError("Outcome masses must sum to one")
    return values


def _members(event: Sequence[int], size: int, limits: MathSettings) -> set[int]:
    labels = outcome_set(event, limits)
    if any(label >= size for label in labels):
        raise ValueError("Event includes an outcome outside the sample space")
    return labels


@authorized_tool(
    description="Probability of an explicit event in a finite weighted sample space.",
    formula="P(A) = Σ_{i∈A} p_i",
    applicability=_SPACE,
    bounds=_BOUNDS,
    source="PROB-SPACE-001",
    result_kind="probability",
    example_result=Fraction(2, 3),
    masses=(Fraction(1, 3), Fraction(2, 3)),
    event=(1,),
)
def finite_event_probability(
    masses: Sequence[Exact],
    event: Sequence[int],
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Sum exact supplied masses after validating the space and event."""
    weights = normalized_masses(masses, limits)
    labels = _members(event, len(weights), limits)
    return sum_exact(tuple(weights[i] for i in labels), limits=limits)


def _partition_joints(
    masses: Sequence[Exact],
    cells: Sequence[Sequence[int]],
    evidence: Sequence[int],
    limits: MathSettings,
) -> tuple[Fraction, ...]:
    weights = normalized_masses(masses, limits)
    check_size(cells, limits)
    target = _members(evidence, len(weights), limits)
    covered: set[int] = set()
    joints: list[Fraction] = []
    for cell in cells:
        labels = _members(cell, len(weights), limits)
        if not labels or not covered.isdisjoint(labels):
            raise ValueError("Partition cells must be nonempty and disjoint")
        covered.update(labels)
        joints.append(
            sum_exact(tuple(weights[i] for i in labels & target), limits=limits)
        )
    if len(covered) != len(weights):
        raise ValueError(
            "Partition must cover all outcomes, including zero-mass outcomes"
        )
    return tuple(joints)


@authorized_tool(
    description="Law of total probability over an explicit finite partition.",
    formula="P(E) = Σ_i P(E ∩ C_i)",
    applicability=_SPACE + " Nonempty, disjoint, exhaustive cells.",
    bounds=_BOUNDS,
    source="COND-TOTAL-001",
    result_kind="probability",
    example_result=Fraction(2, 3),
    masses=(Fraction(1, 3), Fraction(2, 3)),
    cells=((0,), (1,)),
    evidence=(1,),
)
def partition_event_probability(
    masses: Sequence[Exact],
    cells: Sequence[Sequence[int]],
    evidence: Sequence[int],
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Sum evidence joint masses, including zero contributions from null cells."""
    return sum_exact(_partition_joints(masses, cells, evidence, limits), limits=limits)


@authorized_tool(
    description="Bayes posterior for a cell of an explicit finite partition.",
    formula="P(C_i | E) = P(C_i ∩ E) / Σ_j P(C_j ∩ E)",
    applicability=_SPACE + " Valid partition, valid zero-based cell index and P(E)>0.",
    bounds=_BOUNDS,
    source="COND-BAYES-001",
    result_kind="probability",
    example_result=Fraction(1, 3),
    masses=(Fraction(1, 3), Fraction(2, 3)),
    cells=((0,), (1,)),
    evidence=(0, 1),
    index=0,
)
def partition_posterior(
    masses: Sequence[Exact],
    cells: Sequence[Sequence[int]],
    evidence: Sequence[int],
    index: int,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> Fraction:
    """Return a cell posterior using a validated partition and positive evidence."""
    check_count(index, limits)
    joints = _partition_joints(masses, cells, evidence, limits)
    if index >= len(joints):
        raise ValueError("Index outside the partition")
    return conditional_probability(
        joints[index], sum_exact(joints, limits=limits), limits=limits
    )


@authorized_tool(
    description="Test pairwise or mutual independence of explicit finite events.",
    formula="P(A∩B)=P(A)P(B); mutual: joint indicator law factors",
    applicability=_SPACE + " Set mutual=true for mutual independence.",
    bounds=_BOUNDS,
    source="COND-INDEPENDENCE-001",
    result_kind="decision",
    example_result=True,
    masses=(Fraction(1, 4),) * 4,
    events=((0, 1), (0, 2)),
    mutual=True,
)
def finite_event_independence(
    masses: Sequence[Exact],
    events: Sequence[Sequence[int]],
    mutual: bool,
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> bool:
    """Check exact factorization after validating all outcome and event data."""
    if type(mutual) is not bool:
        raise TypeError("mutual must be a boolean")
    weights = normalized_masses(masses, limits)
    check_size(events, limits)
    active: list[tuple[set[int], Fraction]] = []
    for event in events:
        labels = _members(event, len(weights), limits)
        mass = sum_exact(tuple(weights[i] for i in labels), limits=limits)
        if 0 < mass < 1:
            active.append((labels, mass))
    if not mutual:
        for (labels, mass), (previous, prior) in combinations(active, 2):
            joint = sum_exact(
                tuple(weights[i] for i in labels & previous), limits=limits
            )
            if not is_independent(mass, prior, joint, limits=limits):
                return False
        return True

    # Constant indicators do not affect independence. All patterns of the
    # remaining indicators must have positive mass under a product law.
    positive = [(i, mass) for i, mass in enumerate(weights) if mass]
    if 1 << len(active) > len(positive):
        return False
    observed: dict[tuple[bool, ...], Fraction] = {}
    for i, mass in positive:
        pattern = tuple(i in labels for labels, _ in active)
        observed[pattern] = rational(observed.get(pattern, Fraction()) + mass, limits)
    if len(observed) != 1 << len(active):
        return False
    for pattern, mass in observed.items():
        expected = Fraction(1)
        for inside, (_, p) in zip(pattern, active, strict=True):
            expected = rational(expected * (p if inside else 1 - p), limits)
        if mass != expected:
            return False
    return True
