"""Controlled retrieval, planning, validation and deterministic execution."""

import math
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from fractions import Fraction
from time import monotonic
from types import UnionType
from typing import Literal, get_args, get_origin

from alea.agent.plans import Plan, PlanError, Stop, parse, references, resolve
from alea.agent.provider import MockProvider, Provider, Request
from alea.mathematics.validation import MathLimitError
from alea.registry import TOOL_REGISTRY, Result
from alea.retrieval import retrieve
from alea.retrieval.corpus import Concept
from alea.settings import Settings

PROBABILITIES = {"uniform_probability", "complement_probability"}


@dataclass(frozen=True)
class Citation:
    source_id: str
    file: str
    provenance: str
    verification: str

    @classmethod
    def from_concept(cls, concept: Concept) -> "Citation":
        return cls(
            concept.source_id, concept.file, concept.source, concept.verification
        )


@dataclass
class Calculation:
    attempt: int
    step: str
    tool: str
    formula: str
    source: Citation
    arguments: dict[str, object] | None
    tool_version: int
    references: dict[str, str]
    result: Result | None = None
    verified: bool = False
    error: str = ""


@dataclass
class Answer:
    status: Literal[
        "unsupported",
        "solved",
        "needs_clarification",
        "backend_unavailable",
        "resource_limit",
        "internal_error",
        "validation_failed",
    ]
    provider: str
    question: str
    message: str = ""
    attempts: int = 0
    fingerprint: str = ""
    retrieved_sources: tuple[str, ...] = ()
    candidate_tools: tuple[str, ...] = ()
    assumptions: tuple[str, ...] = ()
    evidence: str = ""
    modeling_source: Citation | None = None
    trace: list[Calculation] = field(default_factory=list)
    corrections: list[str] = field(default_factory=list)
    answer_ref: str = ""
    result: Result | None = None
    probability: bool = False


class VerificationError(ValueError):
    """A registry result failed an independent invariant."""


def _matches_result(value: Result, annotation: object) -> bool:
    if get_origin(annotation) is UnionType:
        return any(_matches_result(value, option) for option in get_args(annotation))
    if get_origin(annotation) is tuple:
        item_type, repeat = get_args(annotation)
        return (
            repeat is Ellipsis
            and isinstance(value, tuple)
            and all(type(n) is item_type for n in value)
        )
    return type(value) is annotation


def _verify(tool: str, value: Result, args: dict[str, object], limit: int) -> None:
    if not _matches_result(value, TOOL_REGISTRY[tool].return_type):
        raise VerificationError("Result disagrees with registered return type")
    if isinstance(value, float) and not math.isfinite(value):
        raise VerificationError("Non-finite result")
    if tool in PROBABILITIES and (
        not isinstance(value, Fraction) or not 0 <= value <= 1
    ):
        raise VerificationError("Probability invariant failed")
    if tool == "uniform_probability":
        total = args["total"]
        if not isinstance(total, int) or not isinstance(value, Fraction):
            raise VerificationError("Unexpected cardinality or result type")
        if value * total != args["favorable"]:
            raise VerificationError("Cardinality check failed")
    if tool == "complement_probability":
        p = args["p"]
        if (
            not isinstance(p, (int, Fraction))
            or not isinstance(value, Fraction)
            or p + value != 1
        ):
            raise VerificationError("Complement identity failed")
    if tool in {"variance", "standard_deviation"} and (
        isinstance(value, tuple) or value < 0
    ):
        raise VerificationError("Negative dispersion")
    numbers = value if isinstance(value, tuple) else (value,)
    for number in numbers:
        if isinstance(number, int) and number < 0:
            raise VerificationError("Negative combinatorial count")
        if isinstance(number, (int, Fraction)):
            bits = max(number.numerator.bit_length(), number.denominator.bit_length())
            digits = sys.get_int_max_str_digits()
            if bits > limit or (digits and bits * math.log10(2) >= digits):
                raise MathLimitError("Exact value exceeds output limit")


def _execute(
    plan: Plan,
    sources: dict[str, Concept],
    settings: Settings,
    answer: Answer,
    check_time: Callable[[], None],
) -> Result:
    """Run one validated plan with fresh intermediate values and a shared budget."""
    if len(plan.steps) + len(answer.trace) > settings.agent.max_tool_calls:
        raise MathLimitError("Cumulative tool call limit exceeded")
    values: dict[str, Result] = {}
    for step in plan.steps:
        check_time()
        tool = TOOL_REGISTRY[step.tool]
        args = {key: resolve(arg, values) for key, arg in step.args.items()}
        record = Calculation(
            attempt=answer.attempts,
            step=step.id,
            tool=tool.id,
            formula=tool.formula,
            source=Citation.from_concept(sources[step.source]),
            arguments=args if settings.agent.detailed_trace else None,
            tool_version=tool.version,
            references={
                path: origin
                for key, arg in step.args.items()
                for path, origin in references(arg, "/" + key)
            },
        )
        answer.trace.append(record)
        try:
            value = tool.call(args, limits=settings.math)
            _verify(tool.id, value, args, settings.agent.max_result_bits)
        except (MathLimitError, VerificationError) as error:
            record.error = str(error)
            raise
        except (ValueError, TypeError) as error:
            record.error = str(error)
            raise ValueError(f"{step.id} ({tool.id}): {error}") from error
        record.result = values[step.id] = value
        record.verified = True
        check_time()
    return values[plan.answer_ref]


def solve(
    question: str, settings: Settings, provider: Provider | None = None
) -> Answer:
    provider = MockProvider() if provider is None else provider
    answer = Answer("unsupported", provider.name, question)
    limits = settings.agent
    deadline = monotonic() + limits.max_runtime_seconds

    def check_time() -> None:
        if monotonic() >= deadline:
            raise MathLimitError("Runtime limit exceeded")

    if settings.model.backend != provider.name:
        answer.status = "backend_unavailable"
        answer.message = "Configured provider is unavailable"
        return answer
    if len(question) > settings.app.max_question_chars:
        answer.status = "resource_limit"
        answer.message = "Question exceeds app.max_question_chars"
        return answer
    if not question.strip():
        answer.status = "needs_clarification"
        answer.message = "Veuillez fournir un énoncé."
        return answer
    context = retrieve(question, settings.rag)
    answer.fingerprint = context.corpus_fingerprint
    answer.retrieved_sources = tuple(h.concept.source_id for h in context.hits)
    answer.candidate_tools = tuple(t.id for t in context.tools)
    if monotonic() >= deadline:
        answer.status, answer.message = "resource_limit", "Runtime limit exceeded"
        return answer
    if not context.hits:
        answer.status = (
            "resource_limit" if context.status == "context_limit" else "unsupported"
        )
        answer.message = context.status
        return answer
    sources = {h.concept.source_id: h.concept for h in context.hits}
    feedback = ""
    raw = ""
    try:
        for attempt in range(
            1, min(limits.max_model_calls, 1 + limits.max_retries) + 1
        ):
            check_time()
            answer.attempts = attempt
            request = Request(question, context, attempt, feedback, raw)
            raw = provider.generate(request)
            check_time()
            try:
                plan = parse(raw, context, settings, question=question)
                check_time()
                if isinstance(plan, Stop):
                    answer.status, answer.message = plan.status, plan.message
                    return answer
                if plan.assumptions and not limits.allow_standard_assumptions:
                    answer.status = "needs_clarification"
                    answer.assumptions = plan.assumptions
                    answer.message = "Veuillez confirmer les hypothèses."
                    return answer
                answer.result = _execute(plan, sources, settings, answer, check_time)
                answer.answer_ref = plan.answer_ref
                answer.probability = (
                    next(s.tool for s in plan.steps if s.id == plan.answer_ref)
                    in PROBABILITIES
                )
                answer.assumptions = plan.assumptions
                if plan.grounding:
                    answer.evidence = plan.grounding.evidence
                    answer.modeling_source = Citation.from_concept(
                        sources[plan.grounding.source]
                    )
                answer.status = "solved"
                return answer
            except VerificationError as error:
                answer.status, answer.message = "internal_error", str(error)
                return answer
            except MathLimitError:
                raise
            except (ValueError, TypeError) as error:
                category = (
                    "structure" if isinstance(error, PlanError) else "mathematics"
                )
                feedback = f"{category}: {error}"
                answer.corrections.append(feedback)
    except MathLimitError as error:
        answer.status, answer.message = "resource_limit", str(error)
        return answer
    except OSError as error:
        answer.status, answer.message = "backend_unavailable", type(error).__name__
        return answer
    answer.status, answer.message = "validation_failed", feedback
    return answer
