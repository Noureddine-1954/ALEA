"""Decode untrusted JSON plans against the retrieved registry subset."""

import json
import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from fractions import Fraction
from types import UnionType
from typing import Literal, TypeAlias, get_args, get_origin

from alea.mathematics.validation import MathLimitError
from alea.registry import TOOL_REGISTRY, Result
from alea.retrieval import RetrievalResult
from alea.settings import Settings


class PlanError(ValueError):
    """Correctable structural error."""


@dataclass(frozen=True)
class Ref:
    step: str


Argument: TypeAlias = int | Fraction | Ref | tuple["Argument", ...]


@dataclass(frozen=True)
class Step:
    id: str
    tool: str
    args: dict[str, Argument]
    source: str


@dataclass(frozen=True)
class Grounding:
    """A passage in the question and a retrieved concept used to interpret it."""

    evidence: str
    source: str


@dataclass(frozen=True)
class Plan:
    steps: tuple[Step, ...]
    answer_ref: str
    assumptions: tuple[str, ...]
    grounding: Grounding | None = None


@dataclass(frozen=True)
class Stop:
    status: Literal["needs_clarification", "unsupported"]
    message: str


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise PlanError("Duplicate JSON field")
    return result


def _fields(value: object, *names: str) -> dict[str, object]:
    if not isinstance(value, dict) or value.keys() != set(names):
        raise PlanError(f"Expected fields {', '.join(names)}")
    return value


def _text(value: object) -> str:
    if not isinstance(value, str) or not value.strip():
        raise PlanError("Expected nonempty text")
    try:
        value.encode("utf-8")
    except UnicodeEncodeError as error:
        raise PlanError("Invalid Unicode in plan text") from error
    return value


def _accepts(actual: object, expected: object) -> bool:
    if actual == expected:
        return True
    if get_origin(actual) is UnionType:
        return all(_accepts(t, expected) for t in get_args(actual))
    if get_origin(expected) is UnionType:
        return any(_accepts(actual, t) for t in get_args(expected))
    return (
        get_origin(actual) is tuple
        and get_origin(expected) is Sequence
        and get_args(actual) == (get_args(expected)[0], Ellipsis)
    )


def _argument(
    value: object,
    expected: object,
    prior: dict[str, object],
    settings: Settings,
    depth: int = 0,
) -> Argument:
    if depth > settings.agent.max_argument_depth:
        raise MathLimitError("Argument nesting limit exceeded")
    if isinstance(value, dict) and set(value) == {"ref"}:
        ref = _text(value["ref"])
        if ref not in prior or not _accepts(prior[ref], expected):
            raise PlanError(f"Missing, forward or incompatible reference: {ref}")
        return Ref(ref)
    if type(value) is int and _accepts(int, expected):
        return value
    if isinstance(value, dict) and _accepts(Fraction, expected):
        parts = _fields(value, "numerator", "denominator")
        n, d = parts["numerator"], parts["denominator"]
        if type(n) is int and type(d) is int and d > 0:
            if max(n.bit_length(), d.bit_length()) > settings.math.max_rational_bits:
                raise MathLimitError("Fraction literal exceeds math.max_rational_bits")
            return Fraction(n, d)
    if isinstance(value, list) and get_origin(expected) in (Sequence, tuple):
        types = get_args(expected)
        if len(value) > settings.math.max_enumerated_outcomes:
            raise MathLimitError("Sequence length limit exceeded")
        if get_origin(expected) is tuple and len(types) != len(value):
            raise PlanError("Incorrect tuple length")
        return tuple(
            _argument(
                v,
                types[i] if get_origin(expected) is tuple else types[0],
                prior,
                settings,
                depth + 1,
            )
            for i, v in enumerate(value)
        )
    raise PlanError(f"Invalid argument for {expected}")


def parse(
    raw: str, context: RetrievalResult, settings: Settings, *, question: str = ""
) -> Plan | Stop:
    if len(raw) > settings.agent.max_response_chars:
        raise MathLimitError("Provider response size limit exceeded")
    try:
        data = json.loads(raw, object_pairs_hook=_pairs)
    except PlanError:
        raise
    except (ValueError, RecursionError) as error:
        raise PlanError("Invalid JSON response") from error
    if not isinstance(data, dict):
        raise PlanError("Expected a JSON object")
    if data.get("status") in ("needs_clarification", "unsupported"):
        _fields(data, "status", "message")
        return Stop(data["status"], _text(data["message"]))
    optional = ("grounding",) if "grounding" in data else ()
    _fields(data, "status", "steps", "assumptions", "answer_ref", *optional)
    if data["status"] != "ready":
        raise PlanError("Unknown plan status")
    rows, assumptions = data["steps"], data["assumptions"]
    if not isinstance(rows, list) or not rows or not isinstance(assumptions, list):
        raise PlanError("Expected steps and assumptions arrays")
    if len(rows) > settings.agent.max_plan_steps:
        raise MathLimitError("Plan step limit exceeded")
    notes = tuple(_text(a) for a in assumptions)
    available = {t.id for t in context.tools}
    sources = {h.concept.source_id for h in context.hits}
    grounding = None
    if "grounding" in data:
        fields = _fields(data["grounding"], "evidence", "source")
        grounding = Grounding(_text(fields["evidence"]), _text(fields["source"]))
        if grounding.evidence not in question:
            raise PlanError("Grounding evidence is absent from the question")
        if grounding.source not in sources:
            raise PlanError("Grounding source is absent from retrieval")
    steps = []
    prior: dict[str, object] = {}
    for row in rows:
        obj = _fields(row, "id", "tool", "args", "source")
        key, name, source = (_text(obj[k]) for k in ("id", "tool", "source"))
        if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", key) or key in prior:
            raise PlanError("Invalid or duplicate step ID")
        if name not in available or name not in TOOL_REGISTRY:
            raise PlanError(f"Unauthorized tool: {name}")
        tool = TOOL_REGISTRY[name]
        if source not in sources or source not in tool.source_ids:
            raise PlanError(f"Invalid source for {name}: {source}")
        schema = tool.parameter_schema
        args = _fields(obj["args"], *schema)
        steps.append(
            Step(
                key,
                name,
                {
                    k: _argument(args[k], p.annotation, prior, settings)
                    for k, p in schema.items()
                },
                source,
            )
        )
        prior[key] = tool.return_type
    answer = _text(data["answer_ref"])
    if answer not in prior:
        raise PlanError("Unknown answer_ref")
    return Plan(tuple(steps), answer, notes, grounding)


def references(arg: Argument, path: str) -> Iterator[tuple[str, str]]:
    """Locate dependencies even after a nested argument has been resolved."""
    if isinstance(arg, Ref):
        yield path, arg.step
    elif isinstance(arg, tuple):
        for index, item in enumerate(arg):
            yield from references(item, f"{path}/{index}")


def resolve(arg: Argument, values: dict[str, Result]) -> object:
    if isinstance(arg, Ref):
        return values[arg.step]
    if isinstance(arg, tuple):
        return tuple(resolve(item, values) for item in arg)
    return arg
