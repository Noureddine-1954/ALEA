"""Version 1 mathematical solution records and their strict offline codec."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields, is_dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from functools import cache
from types import UnionType
from typing import Any, Literal, TypeAlias, cast, get_args, get_origin, get_type_hints

from alea.agent import Citation
from alea.agent.plans import decode_json, has_numeric_claim


@dataclass(frozen=True)
class Rational:
    numerator: int
    denominator: int

    def __post_init__(self) -> None:
        if (
            self.denominator <= 0
            or Fraction(self.numerator, self.denominator).denominator
            != self.denominator
        ):
            raise ValueError("Expected a reduced rational with positive denominator")


@dataclass(frozen=True)
class Approximation:
    decimal: str
    rounding: Literal["binary64-shortest", "rounded", "unspecified"]
    absolute_tolerance: str | None = None

    def __post_init__(self) -> None:
        try:
            number = Decimal(self.decimal)
            if not number.is_finite() or abs(number.adjusted()) > 10000:
                raise ValueError("Expected finite decimal")
            if self.absolute_tolerance is not None:
                tol = Decimal(self.absolute_tolerance)
                if not tol.is_finite() or tol < 0:
                    raise ValueError("Invalid tolerance")
        except InvalidOperation as error:
            raise ValueError("Invalid decimal") from error


Finite: TypeAlias = int | Rational | Approximation


def magnitude(value: Finite) -> Fraction:
    if isinstance(value, Rational):
        return Fraction(value.numerator, value.denominator)
    if isinstance(value, Approximation):
        return Fraction(Decimal(value.decimal))
    return Fraction(value)


@dataclass(frozen=True)
class Expression:
    notation: Literal["math", "latex"]
    text: str


@dataclass(frozen=True)
class Exceptional:
    kind: Literal["undefined", "positive_infinity", "negative_infinity"]
    reason: str


@dataclass(frozen=True)
class Quantity:
    kind: Literal["probability", "count", "moment", "density", "scalar"]
    value: Finite | Expression | Exceptional

    def __post_init__(self) -> None:
        if isinstance(self.value, (Expression, Exceptional)):
            return
        n = magnitude(self.value)
        if self.kind == "count" and (type(self.value) is not int or n < 0):
            raise ValueError("Expected a nonnegative integer count")
        if self.kind == "probability" and not 0 <= n <= 1:
            raise ValueError("Probability outside [0,1]")
        if self.kind == "density" and n < 0:
            raise ValueError("Negative density")


@dataclass(frozen=True)
class Interval:
    kind: Literal["interval"]
    lower: Finite | None
    upper: Finite | None
    include_lower: bool
    include_upper: bool

    def __post_init__(self) -> None:
        if (self.lower is None and self.include_lower) or (
            self.upper is None and self.include_upper
        ):
            raise ValueError("Unbounded endpoint cannot be closed")
        if self.lower is not None and self.upper is not None:
            if magnitude(self.lower) > magnitude(self.upper):
                raise ValueError("Reversed interval")


@dataclass(frozen=True)
class Collection:
    kind: Literal["set", "sequence"]
    values: tuple[Finite | str, ...]

    def __post_init__(self) -> None:
        unique = {v if isinstance(v, str) else magnitude(v) for v in self.values}
        if self.kind == "set" and len(unique) != len(self.values):
            raise ValueError("Duplicate set member")


@dataclass(frozen=True)
class Table:
    kind: Literal["table"]
    columns: tuple[str, ...]
    rows: tuple[tuple[Finite | str, ...], ...]

    def __post_init__(self) -> None:
        if not self.columns or len(set(self.columns)) != len(self.columns):
            raise ValueError("Invalid columns")
        if any(len(row) != len(self.columns) for row in self.rows):
            raise ValueError("Invalid row width")


@dataclass(frozen=True)
class Point:
    x: Finite
    y: Finite


@dataclass(frozen=True)
class Distribution:
    kind: Literal["distribution"]
    masses: tuple[Point, ...]

    def __post_init__(self) -> None:
        if len({magnitude(p.x) for p in self.masses}) != len(self.masses):
            raise ValueError("Duplicate support")
        masses = [magnitude(p.y) for p in self.masses]
        if any(m < 0 for m in masses) or sum(masses) != 1:
            raise ValueError("Expected normalized masses")


@dataclass(frozen=True)
class Statement:
    kind: Literal["theory", "decision", "model_text"]
    text: str


MathResult: TypeAlias = (
    Quantity | Interval | Collection | Table | Distribution | Statement
)


@dataclass(frozen=True)
class Curve:
    kind: Literal["pdf", "cdf", "convergence"]
    points: tuple[Point, ...]

    def __post_init__(self) -> None:
        xs = [magnitude(p.x) for p in self.points]
        ys = [magnitude(p.y) for p in self.points]
        if not xs or xs != sorted(set(xs)):
            raise ValueError("Expected ordered distinct sample locations")
        if self.kind == "pdf" and min(ys) < 0:
            raise ValueError("Negative density")
        if self.kind == "cdf" and (ys != sorted(ys) or min(ys) < 0 or max(ys) > 1):
            raise ValueError("Invalid CDF samples")
        if self.kind == "convergence" and any(x <= 0 or x.denominator != 1 for x in xs):
            raise ValueError("Expected positive sample sizes")


@dataclass(frozen=True)
class MassPlot:
    kind: Literal["pmf"]
    law: Distribution


@dataclass(frozen=True)
class Region:
    kind: Literal["shaded_region"]
    density: Curve
    interval: Interval

    def __post_init__(self) -> None:
        if self.density.kind != "pdf":
            raise ValueError("Shading requires a density")
        lo, hi = self.interval.lower, self.interval.upper
        if (
            lo is None
            or hi is None
            or (
                magnitude(lo) < magnitude(self.density.points[0].x)
                or magnitude(hi) > magnitude(self.density.points[-1].x)
            )
        ):
            raise ValueError("Shading exceeds the sampled domain")


@dataclass(frozen=True)
class Comparison:
    kind: Literal["comparison"]
    series: tuple[Curve, ...]
    labels: tuple[str, ...]

    def __post_init__(self) -> None:
        if len(self.series) < 2 or len(self.labels) != len(self.series):
            raise ValueError("Expected labeled comparison series")
        if (
            len({c.kind for c in self.series}) != 1
            or self.series[0].kind == "convergence"
        ):
            raise ValueError("Expected comparable distribution curves")


@dataclass(frozen=True)
class Histogram:
    kind: Literal["histogram"]
    edges: tuple[Finite, ...]
    counts: tuple[int, ...]

    def __post_init__(self) -> None:
        edges = [magnitude(x) for x in self.edges]
        if edges != sorted(set(edges)) or len(edges) != len(self.counts) + 1:
            raise ValueError("Invalid histogram bins")
        if not self.counts or min(self.counts) < 0:
            raise ValueError("Invalid bin counts")


@dataclass(frozen=True)
class Branch:
    parent: str
    child: str
    conditional_mass: Finite


@dataclass(frozen=True)
class Tree:
    kind: Literal["probability_tree"]
    root: str
    branches: tuple[Branch, ...]

    def __post_init__(self) -> None:
        seen = {self.root}
        totals: dict[str, Fraction] = {}
        for branch in self.branches:
            mass = magnitude(branch.conditional_mass)
            if branch.parent not in seen or branch.child in seen or not 0 <= mass <= 1:
                raise ValueError("Invalid probability tree")
            seen.add(branch.child)
            totals[branch.parent] = totals.get(branch.parent, Fraction()) + mass
        if any(total != 1 for total in totals.values()):
            raise ValueError("Sibling branches must normalize")


Graph: TypeAlias = Curve | MassPlot | Region | Comparison | Histogram | Tree


@dataclass(frozen=True)
class Parameter:
    name: str
    value: Finite | bool | tuple[Parameter, ...]


@dataclass(frozen=True)
class Step:
    id: str
    attempt: int
    tool: str
    version: int
    parameters: tuple[Parameter, ...] | None
    formula: Expression
    dependencies: tuple[str, ...]
    citation: str | None
    result: MathResult | None
    checked: bool
    error: str


@dataclass(frozen=True)
class Resources:
    knowledge_enabled: bool
    knowledge_count: int | None
    authorized_tools: tuple[str, ...]
    candidates: tuple[str, ...]
    corpus_hash: str
    policy: Literal["verified", "experimental"]


Status = Literal[
    "solved",
    "partially_solved",
    "ambiguous",
    "insufficient_information",
    "invalid_premises",
    "out_of_scope",
    "execution_failure",
]


@dataclass(frozen=True)
class MathematicalModel:
    target: str
    unit: str
    evidence: str
    grounding_source: str | None
    formula: Expression | None
    parameters: tuple[Parameter, ...] | None


@dataclass(frozen=True)
class Solution:
    schema_version: Literal["1.0"]
    question: str
    language: Literal["fr", "en"]
    status: Status
    concepts: tuple[str, ...]
    assumptions: tuple[str, ...]
    mathematical_model: MathematicalModel
    steps: tuple[Step, ...]
    result: MathResult | None
    answer_ref: str | None
    origin: Literal["authorized_tool", "model", "model_with_sources", "none"]
    verification: Literal["calculation_checked", "unverified", "incomplete", "failed"]
    interpretation: Literal["unverified"]
    retrieved: tuple[Citation, ...]
    citations: tuple[str, ...]
    issue: str
    warnings: tuple[str, ...]
    limitations: tuple[str, ...]
    graphs: tuple[Graph, ...]
    resources: Resources
    provider: str
    model_id: str
    attempts: int
    execution_status: Literal[
        "solved",
        "unsupported",
        "needs_clarification",
        "backend_unavailable",
        "resource_limit",
        "validation_failed",
        "internal_error",
    ]
    extensions: tuple[()] = ()

    def __post_init__(self) -> None:
        if not set(self.concepts) <= CURRICULUM_IDS:
            raise ValueError("Unknown curriculum concept")
        ids = {c.source_id for c in self.retrieved}
        if not set(self.citations) <= ids or len(ids) != len(self.retrieved):
            raise ValueError("Invalid source references")
        grounding = self.mathematical_model.grounding_source
        if grounding is not None and grounding not in self.citations:
            raise ValueError("Missing modeling citation")
        if self.attempts < 0 or self.extensions:
            raise ValueError("Invalid metadata")
        r = self.resources
        if not r.knowledge_enabled and (ids or r.knowledge_count):
            raise ValueError("Disabled knowledge supplied sources")
        if r.knowledge_count is not None and r.knowledge_count < len(ids):
            raise ValueError("Inconsistent source inventory")
        if not set(r.candidates) <= set(r.authorized_tools):
            raise ValueError("Unauthorized candidate")
        seen: dict[tuple[int, str], Step] = {}
        previous = 0
        for step in self.steps:
            key = (step.attempt, step.id)
            if not 1 <= step.attempt <= self.attempts or step.attempt < previous:
                raise ValueError("Invalid attempt order")
            if key in seen or step.tool not in r.authorized_tools or step.version < 1:
                raise ValueError("Invalid executed step")
            if step.citation is not None and step.citation not in ids:
                raise ValueError("Missing step source")
            if any((step.attempt, dep) not in seen for dep in step.dependencies):
                raise ValueError("Missing earlier dependency")
            if step.checked != (step.result is not None) or (
                step.checked and step.error
            ):
                raise ValueError("Inconsistent step verification")
            previous = step.attempt
            seen[key] = step
        if self.status == "partially_solved" and not any(
            step.checked and step.attempt == self.attempts for step in self.steps
        ):
            raise ValueError("Partial solution requires a checked current step")
        if self.status != "solved" and self.result is not None:
            raise ValueError("Terminal result requires solved status")
        if self.status == "solved" and self.result is None:
            raise ValueError("Solved requires a result")
        if self.origin == "authorized_tool":
            final = seen.get((self.attempts, self.answer_ref or ""))
            if self.verification != "calculation_checked":
                raise ValueError("Expected checked execution")
            if not final or not final.checked or final.result != self.result:
                raise ValueError("Final result differs from checked execution")
        elif self.answer_ref or self.verification == "calculation_checked":
            raise ValueError("Unexecuted final calculation")
        if self.origin.startswith("model"):
            if (
                not isinstance(self.result, Statement)
                or self.verification != "unverified"
            ):
                raise ValueError("Direct model answer must be unverified prose")
            if r.policy == "verified" and has_numeric_claim(self.result.text):
                raise ValueError("Uncomputed numerical claim under verified policy")
            if self.origin == "model" and (self.citations or r.policy == "verified"):
                raise ValueError("Uncited direct answer requires experimental policy")
            if self.origin == "model_with_sources" and not self.citations:
                raise ValueError("Grounded prose needs citations")
        if self.origin == "none" and self.result is not None:
            raise ValueError("Result requires provenance")

    def dumps(self) -> str:
        data = asdict(self)
        _decode(Solution, data)
        return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False)

    @classmethod
    def loads(cls, raw: str) -> Solution:
        def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
            result = dict(pairs)
            if len(result) != len(pairs):
                raise ValueError("Duplicate JSON member")
            return result

        return cast(Solution, _decode(cls, json.loads(raw, object_pairs_hook=unique)))


@dataclass(frozen=True)
class ExercisePart:
    question: str
    answer_ref: str | None
    result: MathResult | None
    issue: str


@dataclass(frozen=True)
class ExerciseSolution:
    """A multi-answer artifact alongside the unchanged Solution 1.0 projection."""

    schema_version: Literal["exercise-1.0"]
    solution: Solution
    parts: tuple[ExercisePart, ...]

    def __post_init__(self) -> None:
        if not 1 <= len(self.parts) <= 12:
            raise ValueError("Expected a bounded list of exercise parts")
        steps = {
            step.id: step.result
            for step in self.solution.steps
            if step.attempt == self.solution.attempts and step.checked
        }
        start = 0
        for part in self.parts:
            index = self.solution.question.find(part.question, start)
            if not part.question or index < 0:
                raise ValueError(
                    "Exercise parts must quote the original question in order"
                )
            start = index + len(part.question)
            if part.answer_ref is None:
                if part.result is not None or not part.issue.strip():
                    raise ValueError(
                        "An unresolved part requires an issue and no result"
                    )
            elif (
                part.result is None
                or steps.get(part.answer_ref) != part.result
                or part.issue
            ):
                raise ValueError("Exercise result differs from its checked step")
        if self.solution.status == "solved" and self.status != "solved":
            raise ValueError("Exercise status disagrees with Solution 1.0")
        if (
            self.solution.status == "solved"
            and self.solution.answer_ref != self.parts[0].answer_ref
        ):
            raise ValueError("Solution 1.0 must project the first exercise part")

    @property
    def status(self) -> Literal["solved", "partially_solved", "unresolved"]:
        solved = sum(part.result is not None for part in self.parts)
        return (
            "solved"
            if solved == len(self.parts)
            else "partially_solved"
            if solved
            else "unresolved"
        )

    def dumps(self) -> str:
        return json.dumps(
            asdict(self), ensure_ascii=False, sort_keys=True, allow_nan=False
        )

    @classmethod
    def loads(cls, raw: str) -> ExerciseSolution:
        return cast(ExerciseSolution, _decode(cls, decode_json(raw)))


@cache
def _types(cls: type) -> dict[str, Any]:
    return get_type_hints(cls)


def _decode(annotation: Any, value: object) -> Any:
    origin, args = get_origin(annotation), get_args(annotation)
    if origin is UnionType:
        for option in args:
            try:
                return _decode(option, value)
            except ValueError:
                continue
    elif origin is Literal and any(type(value) is type(a) and value == a for a in args):
        return value
    elif origin is tuple and isinstance(value, (tuple, list)):
        if args:
            return tuple(_decode(args[0], item) for item in value)
        if not value:
            return ()
    elif isinstance(annotation, type) and is_dataclass(annotation):
        if isinstance(value, dict) and set(value) == {
            f.name for f in fields(annotation)
        }:
            return annotation(
                **{k: _decode(t, value[k]) for k, t in _types(annotation).items()}
            )
    elif type(value) is annotation:
        return value
    raise ValueError(f"Invalid value for {annotation}")


def solution_schema() -> dict[str, object]:
    """Export the structural JSON Schema. Constructors enforce math invariants."""
    definitions: dict[str, object] = {}

    def describe(annotation: Any) -> dict[str, object]:
        args = get_args(annotation)
        origin = get_origin(annotation)
        if origin is UnionType:
            return {"anyOf": [describe(a) for a in args]}
        if origin is Literal:
            return {"enum": list(args)}
        if origin is tuple:
            if args:
                return {"type": "array", "items": describe(args[0])}
            return {"type": "array", "maxItems": 0}
        if isinstance(annotation, type) and is_dataclass(annotation):
            name = annotation.__name__
            if name not in definitions:
                definitions[name] = {}
                properties = {k: describe(t) for k, t in _types(annotation).items()}
                definitions[name] = {
                    "type": "object",
                    "properties": properties,
                    "required": list(properties),
                    "additionalProperties": False,
                }
            return {"$ref": f"#/$defs/{name}"}
        return {
            "type": {
                str: "string",
                int: "integer",
                bool: "boolean",
                type(None): "null",
            }[annotation]
        }

    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **describe(Solution),
        "$defs": definitions,
    }


# Stable concept vocabulary from reference curriculum v0.1.0.
CURRICULUM_IDS = frozenset(
    [
        "COMB-PRODUCT-001",
        "COMB-TUPLES-001",
        "COMB-FACTORIAL-001",
        "COMB-ARRANGEMENT-001",
        "COMB-MULTISET-001",
        "COMB-COMBINATION-001",
        "COMB-REPETITION-001",
        "COMB-POWERSET-001",
        "COMB-BINOMIAL-001",
        "COMB-MULTINOMIAL-001",
        "COMB-STIRLING-001",
        "PROB-SPACE-001",
        "PROB-SET-OPS-001",
        "PROB-UNIFORM-001",
        "PROB-COMPLEMENT-001",
        "PROB-UNION-001",
        "PROB-INCLUSION-001",
        "COND-CONDITIONAL-001",
        "COND-INTERSECTION-001",
        "COND-INDEPENDENCE-001",
        "COND-PRODUCT-001",
        "COND-TOTAL-001",
        "COND-BAYES-001",
        "COND-PATH-001",
        "COND-TREE-001",
        "RV-LAW-001",
        "RV-PMF-001",
        "RV-CDF-001",
        "RV-INTERVAL-001",
        "RV-MOMENT-001",
        "RV-EXPECTATION-001",
        "RV-VARIANCE-001",
        "RV-STDDEV-001",
        "RV-NET-GAIN-001",
        "DIST-BERNOULLI-001",
        "DIST-BINOMIAL-001",
        "DIST-BINOMIAL-RANGE-001",
        "DIST-GEOMETRIC-001",
        "DIST-GEOMETRIC-CDF-001",
        "DIST-HYPERGEOMETRIC-001",
        "DIST-HYPERGEOMETRIC-RANGE-001",
        "DIST-POISSON-001",
        "DIST-POISSON-RANGE-001",
        "RV-CONTINUOUS-DENSITY-001",
        "DIST-UNIFORM-PDF-001",
        "DIST-UNIFORM-CDF-001",
        "DIST-UNIFORM-INTERVAL-001",
        "DIST-UNIFORM-MEAN-001",
        "DIST-UNIFORM-VAR-001",
        "DIST-EXP-PDF-001",
        "DIST-EXP-CDF-001",
        "DIST-EXP-INTERVAL-001",
        "DIST-EXP-MEAN-001",
        "DIST-EXP-VAR-001",
        "DIST-NORMAL-PDF-001",
        "DIST-NORMAL-CDF-001",
        "DIST-NORMAL-INTERVAL-001",
        "DIST-NORMAL-MEAN-001",
        "DIST-NORMAL-VAR-001",
    ]
)
