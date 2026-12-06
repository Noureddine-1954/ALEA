"""Controlled retrieval, planning, validation and deterministic execution."""

import hashlib
import json
import math
import re
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field, replace
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from time import monotonic
from types import UnionType
from typing import TYPE_CHECKING, Literal, get_args, get_origin

from alea.agent.http_provider import (
    GATEWAY_UNCONFIGURED,
    ChatProvider,
    GenerationError,
)
from alea.agent.plans import (
    DirectAnswer,
    Outcome,
    Plan,
    PlanError,
    Stop,
    has_numeric_claim,
    parse,
    reference_bindings,
    resolve,
)
from alea.agent.provider import (
    DEMO_FOLLOWUPS,
    MockProvider,
    Provider,
    ProviderError,
    Request,
)
from alea.agent.semantics import SemanticError
from alea.conversation import Turn, bounded_history
from alea.mathematics.validation import MathLimitError
from alea.registry import TOOL_REGISTRY, Result, Tool, ToolRegistry
from alea.retrieval import RetrievalResult, retrieve
from alea.retrieval.corpus import Concept
from alea.retrieval.fit import read_ranker
from alea.settings import Backend, MathSettings, Settings

if TYPE_CHECKING:
    from alea.solution import Solution


@dataclass(frozen=True)
class Citation:
    source_id: str
    file: str
    provenance: str
    verification: str
    document: str = ""
    page: str = ""

    @classmethod
    def from_concept(cls, concept: Concept) -> "Citation":
        return cls(
            concept.source_id,
            concept.file,
            concept.source,
            concept.verification,
            concept.document,
            concept.page,
        )


@dataclass
class Calculation:
    attempt: int
    step: str
    tool: str
    formula: str
    source: Citation | None
    arguments: dict[str, object] | None
    tool_version: int
    references: dict[str, str]
    result: Result | None = None
    verified: bool = False
    error: str = ""
    result_kind: str = "value"
    concept_ids: tuple[str, ...] = ()
    approximate_inputs: bool = False
    reference_details: dict[str, str] = field(default_factory=dict)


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
    direct_sources: tuple[Citation, ...] = ()
    target: str = ""
    unit: str = ""
    trace: list[Calculation] = field(default_factory=list)
    corrections: list[str] = field(default_factory=list)
    answer_ref: str = ""
    result: Result | None = None
    probability: bool = False
    model: str = ""
    valid_plans: int = 0
    direct: bool = False
    language: Literal["fr", "en"] = "fr"
    knowledge_enabled: bool = True
    knowledge_count: int | None = None
    authorized_tools: tuple[str, ...] = ()
    policy: Literal["verified", "experimental"] = "verified"
    retrieved: tuple[Citation, ...] = ()
    stop_reason: str = ""
    model_checks: tuple[str, ...] = ()
    ranking_method: str = "bm25"
    ranking_fallback: str | None = None
    outcomes: tuple[Outcome, ...] = ()
    diagnostic: dict[str, object] | None = None
    tutor_state: str = ""
    context_turns: int = 0

    def solution(self) -> "Solution":
        from alea.solution_adapter import from_answer

        return from_answer(self)


class VerificationError(ValueError):
    """A registry result failed an independent invariant."""


def _matches_result(value: object, annotation: object) -> bool:
    if get_origin(annotation) is UnionType:
        return any(_matches_result(value, option) for option in get_args(annotation))
    if get_origin(annotation) is tuple:
        if not isinstance(value, tuple):
            return False
        members = get_args(annotation)
        if len(members) == 2 and members[1] is Ellipsis:
            return all(_matches_result(item, members[0]) for item in value)
        return len(value) == len(members) and all(
            _matches_result(item, typ) for item, typ in zip(value, members, strict=True)
        )
    return type(value) is annotation


def _verify(
    tool: str,
    value: Result,
    args: dict[str, object],
    limit: int,
    registry: Mapping[str, Tool],
) -> None:
    if not _matches_result(value, registry[tool].return_type):
        raise VerificationError("Result disagrees with registered return type")
    if isinstance(value, float) and not math.isfinite(value):
        raise VerificationError("Non-finite result")
    kind = registry[tool].result_kind
    if kind == "probability" and (
        not isinstance(value, (Fraction, float)) or not 0 <= value <= 1
    ):
        raise VerificationError("Probability invariant failed")
    if kind == "distribution":
        if (
            not isinstance(value, tuple)
            or not value
            or not all(isinstance(row, tuple) for row in value)
        ):
            raise VerificationError("Expected distribution rows")
        xs = [row[0] for row in value if isinstance(row, tuple)]
        masses = [row[1] for row in value if isinstance(row, tuple)]
        if xs != sorted(set(xs)) or any(p < 0 for p in masses) or sum(masses) != 1:
            raise VerificationError("Distribution invariant failed")
    if kind == "set" and (
        not isinstance(value, tuple)
        or any(type(label) is not int for label in value)
        or value != tuple(sorted({label for label in value if isinstance(label, int)}))
    ):
        raise VerificationError("Event labels must be sorted and distinct")
    if kind == "count" and type(value) is not int:
        raise VerificationError("Expected an integer count")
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
    if (kind == "variance" or tool == "standard_deviation") and (
        isinstance(value, tuple) or value < 0
    ):
        raise VerificationError("Negative dispersion")
    if kind == "density" and (isinstance(value, tuple) or value < 0):
        raise VerificationError("Negative density")
    if type(value) is bool:
        return
    numbers = value if isinstance(value, tuple) else (value,)
    for number in (
        item for row in numbers for item in (row if isinstance(row, tuple) else (row,))
    ):
        if isinstance(number, int) and number < 0:
            raise VerificationError("Negative combinatorial count")
        if isinstance(number, (int, Fraction)):
            bits = max(number.numerator.bit_length(), number.denominator.bit_length())
            digits = sys.get_int_max_str_digits()
            if bits > limit or (digits and bits * math.log10(2) >= digits):
                raise MathLimitError("Exact value exceeds output limit")


@lru_cache(maxsize=128)
def _verified_count(
    name: str, version: int, n: int, k: int, math_limits: MathSettings, result_bits: int
) -> Result:
    tool = TOOL_REGISTRY[name]
    if tool.version != version:
        raise VerificationError("Counting tool version changed")
    args: dict[str, object] = {"n": n, "k": k}
    value = tool.call(args, limits=math_limits)
    _verify(name, value, args, result_bits, TOOL_REGISTRY)
    return value


def _execute(
    plan: Plan,
    sources: dict[str, Concept],
    settings: Settings,
    answer: Answer,
    check_time: Callable[[], float],
    registry: Mapping[str, Tool],
    *,
    cache_count: bool = False,
) -> dict[str, Result]:
    """Run one validated plan with fresh intermediate values and a shared budget."""
    if len(plan.steps) + len(answer.trace) > settings.agent.max_tool_calls:
        raise MathLimitError("Cumulative tool call limit exceeded")
    values: dict[str, Result] = {}
    approximate: set[str] = set()
    for step in plan.steps:
        check_time()
        tool = registry[step.tool]
        bindings = {
            path: ref
            for key, arg in step.args.items()
            for path, ref in reference_bindings(arg, "/" + key)
        }
        if plan.outcomes and any(ref.step not in values for ref in bindings.values()):
            continue
        try:
            args = {
                key: resolve(arg, values, settings) for key, arg in step.args.items()
            }
        except PlanError:
            if plan.outcomes:
                continue
            raise
        approximate_inputs = any(ref.step in approximate for ref in bindings.values())
        record = Calculation(
            attempt=answer.attempts,
            step=step.id,
            tool=tool.id,
            formula=tool.formula,
            source=(
                Citation.from_concept(sources[step.source]) if step.source else None
            ),
            arguments=args if settings.agent.detailed_trace else None,
            tool_version=tool.version,
            result_kind=tool.result_kind,
            concept_ids=tool.source_ids,
            references={path: ref.step for path, ref in bindings.items()},
            approximate_inputs=approximate_inputs,
            reference_details={
                path: ref.step
                + "".join(f"[{i}]" for i in ref.path)
                + (" as binary_fraction" if ref.binary_fraction else "")
                for path, ref in bindings.items()
                if ref.path or ref.binary_fraction
            },
        )
        answer.trace.append(record)
        try:
            n, k = args.get("n"), args.get("k")
            if (
                cache_count
                and tool.id in {"combination", "arrangement"}
                and tool is TOOL_REGISTRY[tool.id]
                and type(n) is int
                and type(k) is int
            ):
                value = _verified_count(
                    tool.id,
                    tool.version,
                    n,
                    k,
                    settings.math,
                    settings.agent.max_result_bits,
                )
            else:
                value = tool.call(args, limits=settings.math)
                _verify(tool.id, value, args, settings.agent.max_result_bits, registry)
        except (MathLimitError, VerificationError) as error:
            record.error = str(error)
            raise
        except (ValueError, TypeError) as error:
            record.error = str(error)
            if plan.outcomes:
                continue
            raise ValueError(f"{step.id} ({tool.id}): {error}") from error
        if approximate_inputs or isinstance(value, float):
            approximate.add(step.id)
        record.result = values[step.id] = value
        record.verified = True
        check_time()
    return values


def _explicit_count_plan(request: Request) -> str | None:
    """Recognize only explicit counts of distinct objects without replacement."""
    match = re.fullmatch(
        r"How many (unordered combinations|ordered arrangements) of ([0-9]{1,6}) "
        r"from ([0-9]{1,6}) distinct objects without replacement\?",
        request.question.strip(),
        re.IGNORECASE,
    )
    if match is None:
        return None
    kind, draw, population = match.groups()
    k, n = int(draw), int(population)
    tool = "combination" if kind.lower() == "unordered combinations" else "arrangement"
    if not 0 <= k <= n or not any(c.id == tool for c in request.context.tools):
        return None
    return json.dumps(
        {
            "status": "ready",
            "assumptions": [],
            "steps": [{"id": "count", "tool": tool, "args": {"n": n, "k": k}}],
            "answer_ref": "count",
        }
    )


def solve(
    question: str,
    settings: Settings,
    provider: Provider | None = None,
    *,
    context: RetrievalResult | None = None,
    registry: Mapping[str, Tool] = TOOL_REGISTRY,
    include_knowledge: bool = True,
    excluded_sources: tuple[str, ...] = (),
    excluded_tools: tuple[str, ...] = (),
    policy: str = "verified",
    history: tuple[Turn, ...] = (),
    balanced: bool = False,
    progress: Callable[[str], None] | None = None,
    tutoring: bool = False,
) -> Answer:
    if policy not in {"verified", "experimental"}:
        raise ValueError("policy must be 'verified' or 'experimental'")
    registry = ToolRegistry(registry)
    if excluded_tools:
        registry = registry.excluding(excluded_tools)
    automatic_provider = provider is None and context is None
    if provider is None:
        provider = (
            MockProvider()
            if settings.model.backend == Backend.MOCK
            else ChatProvider(settings)
        )
    answer = Answer("unsupported", provider.name, question, model=settings.model.id)
    answer.language = "en" if settings.app.language == "en" else "fr"
    answer.authorized_tools = tuple(sorted(registry))
    answer.knowledge_enabled = include_knowledge
    answer.policy = "experimental" if policy == "experimental" else "verified"
    limits = settings.agent
    deadline = monotonic() + limits.max_runtime_seconds

    def check_time() -> float:
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise MathLimitError("Runtime limit exceeded")
        return remaining

    if settings.model.backend != provider.name or (
        isinstance(provider, ChatProvider)
        and (not settings.model.id.strip() or not settings.model.base_url)
    ):
        answer.status = "backend_unavailable"
        answer.message = (
            GATEWAY_UNCONFIGURED
            if settings.profile == "gateway" and not settings.model.base_url
            else "Provider unavailable. Check model.id and model.base_url."
        )
        return answer
    if len(question) > settings.app.max_question_chars:
        answer.status = "resource_limit"
        answer.message = "Question exceeds app.max_question_chars"
        return answer
    if not question.strip():
        answer.status = "needs_clarification"
        answer.message = (
            "Veuillez fournir un énoncé."
            if settings.app.language == "fr"
            else "Please enter a probability question."
        )
        return answer
    history = bounded_history(history)
    answer.context_turns = len(history)
    if context is None:
        if progress is not None:
            progress("retrieval")
        ranker = None
        ranking_path = settings.reasoning.ranking_fit_path
        if ranking_path and (include_knowledge or registry):
            try:
                ranker = read_ranker(Path(ranking_path), settings.rag.vocabulary_path)
            except (OSError, ValueError, RecursionError):
                answer.ranking_fallback = "incompatible_fit"
            else:
                answer.ranking_method = "naive_bayes_with_bm25_head"
        query = question
        if history:
            query = f"{question}\n{history[-1].question}"
            if isinstance(provider, MockProvider):
                query = DEMO_FOLLOWUPS.get(question.strip(), query)
        context = retrieve(
            query,
            settings.rag,
            registry=registry,
            include_knowledge=include_knowledge,
            excluded_sources=excluded_sources,
            ranker=ranker,
            preserve_bm25_head=True,
            balanced=balanced,
        )
    allowed_sources = set(excluded_sources)
    context = replace(
        context,
        hits=tuple(
            hit
            for hit in context.hits
            if include_knowledge and hit.concept.source_id not in allowed_sources
        ),
        tools=tuple(
            candidate for candidate in context.tools if candidate.id in registry
        ),
        corpus_fingerprint=(
            context.corpus_fingerprint
            if include_knowledge
            else hashlib.sha256(b"").hexdigest()
        ),
    )
    answer.knowledge_count = context.available_concepts if include_knowledge else 0
    answer.retrieved = tuple(Citation.from_concept(h.concept) for h in context.hits)
    answer.fingerprint = context.corpus_fingerprint
    answer.retrieved_sources = tuple(h.concept.source_id for h in context.hits)
    answer.candidate_tools = tuple(t.id for t in context.tools)
    if context.status == "context_limit" and not context.hits and not context.tools:
        answer.status, answer.message = (
            "resource_limit",
            "Retrieval context budget exceeded",
        )
        return answer
    if monotonic() >= deadline:
        answer.status, answer.message = "resource_limit", "Runtime limit exceeded"
        return answer
    sources = {h.concept.source_id: h.concept for h in context.hits}
    feedback = ""
    raw = ""
    try:
        for attempt in range(
            1, min(limits.max_model_calls, 1 + limits.max_retries) + 1
        ):
            remaining = check_time()
            answer.attempts = attempt
            if progress is not None:
                progress("planning" if attempt == 1 else "correction")
            request = Request(
                question,
                context,
                attempt,
                feedback,
                raw,
                remaining,
                settings.app.language,
                registry,
                policy,
                history,
                progress,
                tutoring,
            )
            raw = ""
            try:
                local_plan = (
                    _explicit_count_plan(request)
                    if automatic_provider
                    and settings.agent.deterministic_counting
                    and settings.model.backend != Backend.MOCK
                    and policy == "verified"
                    and not history
                    and attempt == 1
                    else None
                )
                if local_plan is not None:
                    raw = local_plan
                else:
                    raw = provider.generate(request)
                check_time()
                if progress is not None:
                    progress("validation")
                plan = parse(
                    raw, context, settings, question=question, registry=registry
                )
                check_time()
                if isinstance(plan, Stop):
                    answer.stop_reason = plan.reason
                    answer.status, answer.message = plan.status, plan.message
                    return answer
                if isinstance(plan, DirectAnswer):
                    numeric = has_numeric_claim(plan.message)
                    if policy == "verified" and (numeric or not plan.sources):
                        answer.stop_reason = "policy_rejected"
                        answer.status = "unsupported"
                        answer.message = (
                            "A verified theoretical answer requires retrieved "
                            "sources and no uncomputed numerical claim."
                        )
                        return answer
                    answer.status = "solved"
                    answer.message = plan.message
                    answer.direct = True
                    answer.direct_sources = tuple(
                        Citation.from_concept(sources[source])
                        for source in plan.sources
                    )
                    return answer
                answer.valid_plans += 1
                if plan.assumptions and not limits.allow_standard_assumptions:
                    answer.status = "needs_clarification"
                    answer.assumptions = plan.assumptions
                    answer.message = (
                        "Veuillez confirmer les hypothèses."
                        if settings.app.language == "fr"
                        else "Please confirm the assumptions."
                    )
                    return answer
                answer.model_checks = ()
                if progress is not None:
                    progress("calculation")
                answer.assumptions = plan.assumptions
                answer.outcomes = plan.outcomes
                answer.model_checks = tuple(
                    f"{c.step}: {c.premise}={c.value}" for c in plan.conditions
                )
                if plan.grounding:
                    answer.evidence = plan.grounding.evidence
                    answer.target = plan.grounding.target
                    answer.unit = plan.grounding.unit
                    answer.modeling_source = Citation.from_concept(
                        sources[plan.grounding.source]
                    )
                values = _execute(
                    plan,
                    sources,
                    settings,
                    answer,
                    check_time,
                    registry,
                    cache_count=local_plan is not None,
                )
                if plan.outcomes and any(
                    part.answer_ref not in values for part in plan.outcomes
                ):
                    answer.status = "validation_failed"
                    return answer
                answer.result = values[plan.answer_ref]
                answer.answer_ref = plan.answer_ref
                selected = next(s.tool for s in plan.steps if s.id == plan.answer_ref)
                answer.probability = registry[selected].result_kind == "probability"
                if local_plan is not None:
                    answer.provider, answer.model = "deterministic", ""
                answer.status = "solved"
                return answer
            except VerificationError as error:
                answer.status, answer.message = "internal_error", str(error)
                return answer
            except MathLimitError:
                raise
            except (ValueError, TypeError) as error:
                if isinstance(error, GenerationError):
                    answer.diagnostic = error.diagnostic
                    if (
                        feedback == f"structure: {error}"
                        and not request.previous_response
                    ):
                        break
                category = (
                    "model consistency"
                    if isinstance(error, SemanticError)
                    else "structure"
                    if isinstance(error, PlanError)
                    else "mathematics"
                )
                feedback = f"{category}: {error}"
                answer.corrections.append(feedback)
    except MathLimitError as error:
        answer.status, answer.message = "resource_limit", str(error)
        return answer
    except ProviderError as error:
        answer.status, answer.message = "backend_unavailable", str(error)
        answer.diagnostic = error.diagnostic
        return answer
    except OSError as error:
        answer.status, answer.message = "backend_unavailable", type(error).__name__
        return answer
    answer.status, answer.message = "validation_failed", feedback
    return answer
