"""Small declaration decorator for explicitly authorized math functions."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, TypeVar

LimitName = Literal["max_count_input", "max_enumerated_outcomes", "max_rational_bits"]
ResultKind = Literal[
    "value",
    "probability",
    "density",
    "variance",
    "decision",
    "set",
    "count",
    "distribution",
    "moment",
]
Function = TypeVar("Function", bound=Callable[..., object])


@dataclass(frozen=True)
class AuthorizedToolSpec:
    description: str
    formula: str
    applicability: str
    bounds: tuple[LimitName, ...]
    source: str
    example_result: object
    result_kind: ResultKind
    example_arguments: dict[str, object]


def authorized_tool(
    *,
    description: str,
    formula: str,
    applicability: str,
    bounds: tuple[LimitName, ...],
    source: str,
    example_result: object,
    result_kind: ResultKind = "value",
    **example_arguments: object,
) -> Callable[[Function], Function]:
    """Mark one function in a trusted math module for registry discovery."""

    def decorate(function: Function) -> Function:
        function.__dict__["__alea_tool_spec__"] = AuthorizedToolSpec(
            description,
            formula,
            applicability,
            bounds,
            source,
            example_result,
            result_kind,
            dict(example_arguments),
        )
        return function

    return decorate
