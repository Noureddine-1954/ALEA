"""Finite events encoded as sets of nonnegative integer outcome labels."""

from collections.abc import Sequence

from alea.mathematics.tooling import LimitName, authorized_tool
from alea.mathematics.validation import DEFAULT_LIMITS, check_count, check_size
from alea.settings import MathSettings

_BOUNDS: tuple[LimitName, ...] = ("max_count_input", "max_enumerated_outcomes")
_SOURCE = "PROB-SET-OPS-001"
_SHARED = "Distinct nonnegative integer labels in each event, from a shared universe."


def outcome_set(event: Sequence[int], limits: MathSettings) -> set[int]:
    """Validate labels and reject duplicate list entries."""
    check_size(event, limits)
    for outcome in event:
        check_count(outcome, limits)
    labels = set(event)
    if len(labels) != len(event):
        raise ValueError("Event contains duplicate outcome labels")
    return labels


@authorized_tool(
    description="Union of explicit finite event sets.",
    formula="A ∪ B",
    applicability=_SHARED,
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="set",
    example_result=(1, 2, 3),
    a=(1, 2),
    b=(2, 3),
)
def event_union(
    a: Sequence[int], b: Sequence[int], *, limits: MathSettings = DEFAULT_LIMITS
) -> tuple[int, ...]:
    """Return the sorted union, including the empty event when appropriate."""
    result = outcome_set(a, limits) | outcome_set(b, limits)
    ordered = tuple(sorted(result))
    check_size(ordered, limits)
    return ordered


@authorized_tool(
    description="Intersection of explicit finite event sets.",
    formula="A ∩ B",
    applicability=_SHARED,
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="set",
    example_result=(2,),
    a=(1, 2),
    b=(2, 3),
)
def event_intersection(
    a: Sequence[int], b: Sequence[int], *, limits: MathSettings = DEFAULT_LIMITS
) -> tuple[int, ...]:
    """Return sorted common labels. An empty result means disjoint events."""
    return tuple(sorted(outcome_set(a, limits) & outcome_set(b, limits)))


@authorized_tool(
    description="Difference of explicit finite event sets.",
    formula="A ∖ B",
    applicability=_SHARED,
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="set",
    example_result=(1,),
    a=(1, 3),
    b=(2, 3),
)
def event_difference(
    a: Sequence[int], b: Sequence[int], *, limits: MathSettings = DEFAULT_LIMITS
) -> tuple[int, ...]:
    """Return sorted labels in A that are absent from B."""
    return tuple(sorted(outcome_set(a, limits) - outcome_set(b, limits)))


@authorized_tool(
    description="Complement of an explicit event in a finite sample space.",
    formula="Ω ∖ A",
    applicability="Nonempty universe of distinct labels, with A a subset of Ω.",
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="set",
    example_result=(0, 2),
    universe=(0, 1, 2),
    event=(1,),
)
def event_complement(
    universe: Sequence[int],
    event: Sequence[int],
    *,
    limits: MathSettings = DEFAULT_LIMITS,
) -> tuple[int, ...]:
    """Validate containment before taking the complement."""
    space, selected = outcome_set(universe, limits), outcome_set(event, limits)
    if not space or not selected <= space:
        raise ValueError("Expected an event contained in a nonempty universe")
    return tuple(sorted(space - selected))


@authorized_tool(
    description="Cardinality of an explicit finite event set.",
    formula="|A|",
    applicability=_SHARED,
    bounds=_BOUNDS,
    source=_SOURCE,
    result_kind="count",
    example_result=2,
    event=(0, 3),
)
def event_cardinality(
    event: Sequence[int], *, limits: MathSettings = DEFAULT_LIMITS
) -> int:
    """Count validated labels. The impossible event has cardinality zero."""
    return len(outcome_set(event, limits))
