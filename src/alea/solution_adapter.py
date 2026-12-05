"""Project trusted solver execution into the versioned mathematical contract."""

from decimal import Context, Decimal, localcontext
from fractions import Fraction
from typing import Literal

from alea.agent import Answer, Calculation
from alea.solution import (
    CURRICULUM_IDS,
    Approximation,
    Collection,
    Distribution,
    ExercisePart,
    ExerciseSolution,
    Expression,
    Finite,
    MathematicalModel,
    MathResult,
    Parameter,
    Point,
    Quantity,
    Rational,
    Resources,
    Solution,
    Statement,
    Status,
    Step,
)


def _finite(value: object) -> Finite:
    if type(value) is int:
        return value
    if isinstance(value, Fraction):
        return Rational(value.numerator, value.denominator)
    if isinstance(value, float):
        return Approximation(repr(value), "binary64-shortest")
    raise ValueError("Unsupported numerical value")


def _parameter(name: str, value: object) -> Parameter:
    if isinstance(value, (list, tuple)):
        return Parameter(
            name, tuple(_parameter(str(i), v) for i, v in enumerate(value))
        )
    if isinstance(value, bool):
        return Parameter(name, value)
    return Parameter(name, _finite(value))


def _result(row: Calculation) -> MathResult | None:
    value = row.result
    if value is None:
        return None
    if isinstance(value, bool):
        return Statement("decision", "true" if value else "false")
    if isinstance(value, tuple):
        if row.result_kind == "distribution":
            return Distribution(
                "distribution",
                tuple(
                    Point(_finite(x), _finite(p))
                    for item in value
                    if isinstance(item, tuple)
                    for x, p in (item,)
                ),
            )
        return Collection(
            "set" if row.result_kind == "set" else "sequence",
            tuple(item for item in value if isinstance(item, int)),
        )
    kind: Literal["count", "moment", "density", "probability", "scalar"]
    if row.result_kind == "probability":
        kind = "probability"
    elif row.result_kind == "density":
        kind = "density"
    elif row.result_kind in ("variance", "moment") or row.tool in {
        "expectation",
        "standard_deviation",
        "discrete_moment",
        "uniform_mean",
        "normal_mean",
        "exponential_mean",
    }:
        kind = "moment"
    elif row.result_kind == "count" or (
        isinstance(value, int) and any(i.startswith("COMB-") for i in row.concept_ids)
    ):
        kind = "count"
    else:
        kind = "scalar"
    if row.approximate_inputs and isinstance(value, (Fraction, int)):
        fraction = Fraction(value)
        with localcontext(Context(prec=17)):
            decimal = Decimal(fraction.numerator) / Decimal(fraction.denominator)
        return Quantity(kind, Approximation(str(decimal), "rounded"))
    return Quantity(kind, _finite(value))


def from_answer(answer: Answer) -> Solution:
    steps = tuple(
        Step(
            row.step,
            row.attempt,
            row.tool,
            row.tool_version,
            tuple(_parameter(k, v) for k, v in sorted(row.arguments.items()))
            if row.arguments is not None
            else None,
            Expression("math", row.formula),
            tuple(dict.fromkeys(row.references.values())),
            row.source.source_id if row.source else None,
            _result(row),
            row.verified,
            row.error,
        )
        for row in answer.trace
    )
    status: Status
    if answer.status == "solved":
        status = "solved"
    elif answer.stop_reason == "invalid_premises":
        status = "invalid_premises"
    elif answer.stop_reason == "ambiguous":
        status = "ambiguous"
    elif answer.status == "needs_clarification":
        status = "insufficient_information"
    elif answer.stop_reason == "policy_rejected":
        status = "execution_failure"
    elif answer.status == "unsupported":
        status = "out_of_scope"
    elif answer.status in {"validation_failed", "resource_limit"} and any(
        s.checked and s.attempt == answer.attempts for s in steps
    ):
        status = "partially_solved"
    else:
        status = "execution_failure"
    final = next(
        (
            s
            for s in steps
            if s.id == answer.answer_ref and s.attempt == answer.attempts and s.checked
        ),
        None,
    )
    sources = [
        s.citation
        for s in steps
        if s.checked
        and s.citation
        and s.attempt == answer.attempts
        and status in {"solved", "partially_solved"}
    ]
    sources.extend(s.source_id for s in answer.direct_sources)
    if answer.modeling_source:
        sources.append(answer.modeling_source.source_id)
    concepts = tuple(
        sorted(
            {i for row in answer.trace for i in row.concept_ids if i in CURRICULUM_IDS}
            | (set(sources) & CURRICULUM_IDS)
        )
    )
    return Solution(
        schema_version="1.0",
        question=answer.question,
        language=answer.language,
        status=status,
        concepts=concepts,
        assumptions=answer.assumptions,
        mathematical_model=MathematicalModel(
            answer.target,
            answer.unit,
            answer.evidence,
            answer.modeling_source.source_id if answer.modeling_source else None,
            final.formula if final else None,
            final.parameters if final else None,
        ),
        steps=steps,
        result=Statement(
            "model_text" if answer.policy == "experimental" else "theory",
            answer.message,
        )
        if answer.direct
        else final.result
        if final
        else None,
        answer_ref=answer.answer_ref or None,
        origin="model_with_sources"
        if answer.direct_sources
        else "model"
        if answer.direct
        else "authorized_tool"
        if final
        else "none",
        verification="unverified"
        if answer.direct
        else "calculation_checked"
        if final
        else "failed"
        if answer.status == "internal_error"
        else "incomplete",
        interpretation="unverified",
        retrieved=answer.retrieved,
        citations=tuple(dict.fromkeys(sources)),
        issue="" if status == "solved" else answer.message,
        warnings=tuple(answer.corrections),
        limitations=(
            (
                ("Direct model response has no checked calculation.",)
                if answer.direct
                else ()
            )
            + (
                (
                    "Declared conditions agree with the selected tools: "
                    + ", ".join(answer.model_checks),
                )
                if answer.model_checks
                else ()
            )
            + tuple(
                f"{row.attempt}/{row.step} {path} uses {reference}."
                for row in answer.trace
                for path, reference in row.reference_details.items()
            )
            + tuple(
                f"{row.attempt}/{row.step} depends on approximate input."
                for row in answer.trace
                if row.approximate_inputs
            )
        ),
        graphs=(),
        resources=Resources(
            answer.knowledge_enabled,
            answer.knowledge_count,
            answer.authorized_tools,
            answer.candidate_tools,
            answer.fingerprint if answer.knowledge_enabled else "",
            answer.policy,
        ),
        provider=answer.provider,
        model_id=answer.model,
        attempts=answer.attempts,
        execution_status=answer.status,
    )


def exercise_from_answer(
    answer: Answer, solution: Solution | None = None
) -> ExerciseSolution | None:
    if not answer.outcomes:
        return None
    base = solution if solution is not None else from_answer(answer)
    steps = {
        step.id: step.result
        for step in base.steps
        if step.attempt == base.attempts and step.checked
    }
    issue = (
        "Le calcul nécessaire à cette question n’a pas pu être validé."
        if answer.language == "fr"
        else "The calculation needed for this question could not be verified."
    )
    parts = []
    for item in answer.outcomes:
        value = steps.get(item.answer_ref)
        parts.append(
            ExercisePart(
                item.question,
                item.answer_ref if value is not None else None,
                value,
                "" if value is not None else item.issue or issue,
            )
        )
    return ExerciseSolution("exercise-1.0", base, tuple(parts))
