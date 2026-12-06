"""Decode untrusted JSON plans against the retrieved registry subset."""

import json
import re
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from types import UnionType
from typing import Literal, TypeAlias, get_args, get_origin

from alea.agent.semantics import (
    CONDITIONS,
    Condition,
    check_condition,
    check_reference_role,
)
from alea.mathematics.validation import MathLimitError, rational
from alea.registry import TOOL_REGISTRY, Result, Tool
from alea.retrieval import RetrievalResult
from alea.settings import Settings


class PlanError(ValueError):
    """Correctable structural error."""


def has_numeric_claim(text: str) -> bool:
    """Existing verified-direct policy screen for numeral-like text."""
    return re.search(r"(?<![A-Za-z])[+-]?\d+(?:[.,]\d+)?", text) is not None


@dataclass(frozen=True)
class Ref:
    step: str
    path: tuple[int, ...] = ()
    binary_fraction: bool = False


Argument: TypeAlias = bool | int | Fraction | Ref | tuple["Argument", ...]


@dataclass(frozen=True)
class Step:
    id: str
    tool: str
    args: dict[str, Argument]
    source: str = ""


@dataclass(frozen=True)
class Grounding:
    """A passage in the question and a retrieved concept used to interpret it."""

    evidence: str
    source: str
    target: str = ""
    unit: str = ""


@dataclass(frozen=True)
class Outcome:
    question: str
    answer_ref: str
    issue: str


@dataclass(frozen=True)
class Plan:
    steps: tuple[Step, ...]
    answer_ref: str
    assumptions: tuple[str, ...]
    grounding: Grounding | None = None
    conditions: tuple[Condition, ...] = ()
    outcomes: tuple[Outcome, ...] = ()


@dataclass(frozen=True)
class Stop:
    status: Literal["needs_clarification", "unsupported"]
    message: str
    reason: str = ""


@dataclass(frozen=True)
class DirectAnswer:
    message: str
    sources: tuple[str, ...]


def _pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise PlanError("Duplicate JSON field")
    return result


def decode_json(raw: str) -> object:
    def reject_constant(token: str) -> object:
        raise PlanError(f"Non-finite JSON constant: {token}")

    decoded: object = json.loads(
        raw, object_pairs_hook=_pairs, parse_constant=reject_constant
    )
    return decoded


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
    if get_origin(actual) is tuple:
        members = get_args(actual)
        if get_origin(expected) is Sequence:
            item = get_args(expected)[0]
            return (
                len(members) == 2
                and members[1] is Ellipsis
                and _accepts(members[0], item)
            )
        if get_origin(expected) is tuple:
            other = get_args(expected)
            return len(members) == len(other) and all(
                _accepts(a, b) for a, b in zip(members, other, strict=True)
            )
    return False


def _projected_type(annotation: object, path: tuple[int, ...]) -> object:
    if not path:
        return annotation
    if get_origin(annotation) is UnionType:
        branches = [_projected_type(branch, path) for branch in get_args(annotation)]
        combined = branches[0]
        for other in branches[1:]:
            if combined != other:
                combined = _type_union(combined, other)
        return combined
    if get_origin(annotation) is not tuple:
        raise PlanError("Projection requires a tuple result")
    members = get_args(annotation)
    index, *rest = path
    if len(members) == 2 and members[1] is Ellipsis:
        return _projected_type(members[0], tuple(rest))
    if index >= len(members):
        raise PlanError("Projected index outside the declared tuple shape")
    return _projected_type(members[index], tuple(rest))


def _type_union(left: object, right: object) -> object:
    if isinstance(left, (type, UnionType)) and isinstance(right, (type, UnionType)):
        return left | right
    raise PlanError("Projection yields incompatible alternative shapes")


def _reference(
    value: dict[str, object],
    expected: object,
    prior: dict[str, object],
    settings: Settings,
) -> Ref:
    if not value.keys() <= {"ref", "path", "as"}:
        raise PlanError("Unknown reference field")
    ref = _text(value["ref"])
    if ref not in prior:
        raise PlanError(f"Missing or forward reference: {ref}")
    path = value.get("path", [])
    if not isinstance(path, list) or any(type(i) is not int or i < 0 for i in path):
        raise PlanError("Reference path must contain nonnegative tuple indices")
    if len(path) > settings.agent.max_argument_depth:
        raise MathLimitError("Reference path depth limit exceeded")
    projection = tuple(path)
    annotation = _projected_type(prior[ref], projection)
    conversion = value.get("as")
    if conversion is not None and conversion != "binary_fraction":
        raise PlanError("Unknown reference conversion")
    if conversion is not None:
        members = (
            get_args(annotation)
            if get_origin(annotation) is UnionType
            else (annotation,)
        )
        if float not in members or not all(
            t in (int, Fraction, float) for t in members
        ):
            raise PlanError(
                "Binary fraction conversion requires an approximate scalar result"
            )
        annotation = Fraction
    if not _accepts(annotation, expected):
        raise PlanError(f"Incompatible reference: {ref}")
    return Ref(ref, projection, conversion is not None)


def _argument(
    value: object,
    expected: object,
    prior: dict[str, object],
    settings: Settings,
    depth: int = 0,
) -> Argument:
    if depth > settings.agent.max_argument_depth:
        raise MathLimitError("Argument nesting limit exceeded")
    if isinstance(value, dict) and "ref" in value:
        return _reference(value, expected, prior, settings)
    if type(value) is bool and _accepts(bool, expected):
        return value
    if type(value) is int and _accepts(int, expected):
        if value.bit_length() > settings.math.max_rational_bits:
            raise MathLimitError("Integer literal exceeds math.max_rational_bits")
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
    raw: str,
    context: RetrievalResult,
    settings: Settings,
    *,
    question: str = "",
    registry: Mapping[str, Tool] = TOOL_REGISTRY,
) -> Plan | Stop | DirectAnswer:
    if len(raw) > settings.agent.max_response_chars:
        raise MathLimitError("Provider response size limit exceeded")
    try:
        data = decode_json(raw)
    except PlanError:
        raise
    except (ValueError, RecursionError) as error:
        raise PlanError("Invalid JSON response") from error
    if not isinstance(data, dict):
        raise PlanError("Expected a JSON object")
    if data.get("status") == "direct_answer":
        _fields(data, "status", "message", "sources")
        message = _text(data["message"])
        sources = data["sources"]
        if not isinstance(sources, list):
            raise PlanError("Expected source identifier array")
        available_sources = {hit.concept.source_id for hit in context.hits}
        parsed_sources = tuple(_text(source) for source in sources)
        if any(source not in available_sources for source in parsed_sources):
            raise PlanError("Direct-answer citation is absent from retrieval")
        return DirectAnswer(message, parsed_sources)
    if data.get("status") in (
        "ambiguous",
        "insufficient_information",
        "invalid_premises",
    ):
        _fields(data, "status", "message")
        return Stop("needs_clarification", _text(data["message"]), data["status"])
    if data.get("status") in ("needs_clarification", "unsupported"):
        _fields(data, "status", "message")
        return Stop(data["status"], _text(data["message"]))
    optional = tuple(
        key for key in ("grounding", "conditions", "outcomes") if key in data
    )
    _fields(data, "status", "steps", "assumptions", "answer_ref", *optional)
    if data["status"] != "ready":
        raise PlanError("Unknown plan status")
    rows, assumptions = data["steps"], data["assumptions"]
    if not isinstance(rows, list) or not rows or not isinstance(assumptions, list):
        raise PlanError("Expected steps and assumptions arrays")
    if len(rows) > settings.agent.max_plan_steps:
        raise MathLimitError("Plan step limit exceeded")
    notes = tuple(_text(a) for a in assumptions)
    sources = {h.concept.source_id for h in context.hits}
    grounding = None
    if data.get("grounding") is not None:
        entry = data["grounding"]
        labels = (
            ("target", "unit")
            if isinstance(entry, dict) and ("target" in entry or "unit" in entry)
            else ()
        )
        fields = _fields(entry, "evidence", "source", *labels)
        unit = fields.get("unit", "")
        if not isinstance(unit, str):
            raise PlanError("Expected unit text")
        grounding = Grounding(
            _text(fields["evidence"]),
            _text(fields["source"]),
            _text(fields["target"]) if labels else "",
            _text(unit) if unit else "",
        )
        if grounding.evidence not in question:
            raise PlanError("Grounding evidence is absent from the question")
        if grounding.source not in sources:
            raise PlanError("Grounding source is absent from retrieval")
    steps = []
    prior: dict[str, object] = {}
    producers: dict[str, Tool] = {}
    for row in rows:
        optional_source = (
            ("source",) if isinstance(row, dict) and "source" in row else ()
        )
        obj = _fields(row, "id", "tool", "args", *optional_source)
        key, name = (_text(obj[k]) for k in ("id", "tool"))
        source_value = obj.get("source", "")
        if not isinstance(source_value, str):
            raise PlanError("Expected source identifier text")
        source = _text(source_value) if source_value else ""
        if not re.fullmatch("[A-Za-z][A-Za-z0-9_]*", key) or key in prior:
            raise PlanError("Invalid or duplicate step ID")
        if name not in registry:
            raise PlanError(f"Unauthorized tool: {name}")
        tool = registry[name]
        if source and (source not in sources or source not in tool.source_ids):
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
        for label, argument in steps[-1].args.items():
            if isinstance(argument, Ref) and not argument.path:
                check_reference_role(producers[argument.step], tool, (label,))
        prior[key] = tool.return_type
        producers[key] = tool
    answer = _text(data["answer_ref"])
    if answer not in prior:
        raise PlanError("Unknown answer_ref")
    declared = data.get("conditions", [])
    if (
        not isinstance(declared, list)
        or len(declared) > settings.math.max_enumerated_outcomes
    ):
        raise PlanError("Expected a bounded conditions array")
    conditions: list[Condition] = []
    seen: set[tuple[str, str]] = set()
    for entry in declared:
        fields = _fields(entry, "step", "premise", "value")
        condition = Condition(*(_text(fields[k]) for k in ("step", "premise", "value")))
        key_pair = (condition.step, condition.premise)
        if condition.step not in producers or key_pair in seen:
            raise PlanError("Unknown step or duplicate model condition")
        if condition.value not in CONDITIONS.get(condition.premise, ()):
            raise PlanError("Unknown mathematical condition")
        check_condition(condition, producers[condition.step])
        conditions.append(condition)
        seen.add(key_pair)
    outcomes = _outcomes(data.get("outcomes", []), question, prior, answer)
    return Plan(tuple(steps), answer, notes, grounding, tuple(conditions), outcomes)


def numbered_questions(question: str) -> tuple[str, ...]:
    """Recognize explicit numbered question lines, without splitting their setup."""
    lines = re.findall(r"(?m)^[ \t]*([1-9]\d*)[.)][ \t]+([^\r\n]+)", question)
    if len(lines) < 2 or [index for index, _ in lines] != [
        str(n) for n in range(1, len(lines) + 1)
    ]:
        return ()
    return tuple(text.strip() for _, text in lines)


def _outcomes(
    data: object, question: str, prior: Mapping[str, object], primary: str
) -> tuple[Outcome, ...]:
    if not isinstance(data, list) or len(data) > 12:
        raise PlanError("Expected at most twelve subquestion outcomes")
    numbered = numbered_questions(question)
    if numbered and len(numbered) != len(data):
        raise PlanError("List every numbered subquestion in outcomes, in order")
    result = []
    start = 0
    for index, row in enumerate(data):
        fields = _fields(row, "question", "answer_ref", "issue")
        text = _text(fields["question"])
        ref, issue = fields["answer_ref"], fields["issue"]
        if (
            not isinstance(ref, str)
            or not isinstance(issue, str)
            or bool(ref) == bool(issue.strip())
            or (ref and ref not in prior)
            or len(issue) > 350
            or (issue and has_numeric_claim(issue))
            or len(text) > 1200
        ):
            raise PlanError(
                "Each subquestion needs one checked step or an explicit issue"
            )
        if numbered:
            original = numbered[index]
            if text.replace("’", "'").split() != original.replace("’", "'").split():
                raise PlanError("Quote each numbered subquestion in the original order")
            text = original
        position = question.find(text, start)
        if position < 0:
            raise PlanError("Quote each subquestion verbatim, in the original order")
        start = position + len(text)
        result.append(Outcome(text, ref, issue.strip()))
    if (
        result
        and next((row.answer_ref for row in result if row.answer_ref), "") != primary
    ):
        raise PlanError("answer_ref must select the first executable subquestion")
    return tuple(result)


def reference_bindings(arg: Argument, path: str) -> Iterator[tuple[str, Ref]]:
    """Locate dependencies even after a nested argument has been resolved."""
    if isinstance(arg, Ref):
        yield path, arg
    elif isinstance(arg, tuple):
        for index, item in enumerate(arg):
            yield from reference_bindings(item, f"{path}/{index}")


def resolve(arg: Argument, values: dict[str, Result], settings: Settings) -> object:
    if isinstance(arg, Ref):
        value: object = values[arg.step]
        for index in arg.path:
            if not isinstance(value, tuple) or index >= len(value):
                raise PlanError(f"Projected index outside the result of {arg.step}")
            value = value[index]
        if arg.binary_fraction:
            if type(value) not in (float, int, Fraction):
                raise PlanError("Binary fraction conversion requires a numeric scalar")
            if isinstance(value, (float, int, Fraction)):
                return rational(Fraction(value), settings.math)
        return value
    if isinstance(arg, tuple):
        return tuple(resolve(item, values, settings) for item in arg)
    return arg
