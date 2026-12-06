"""Render only registry results as numerical answers."""

import json
from dataclasses import asdict
from decimal import Context, Decimal, localcontext
from fractions import Fraction

from alea.agent import Answer, Citation
from alea.agent.explain import explanation
from alea.settings import Language
from alea.solution_adapter import exercise_from_answer


def _fraction(value: object) -> dict[str, int]:
    if isinstance(value, Fraction):
        return {"numerator": value.numerator, "denominator": value.denominator}
    raise TypeError("Unsupported response value")


def _citation(source: Citation) -> str:
    location = f" · {source.document} · p. {source.page}" if source.document else ""
    return (
        f"{source.source_id} · {source.file} · "
        f"{source.provenance}{location} [{source.verification}]"
    )


def render(
    answer: Answer,
    *,
    structured: bool,
    language: Language = Language.FR,
    trace: bool = True,
) -> str:
    if answer.provider == "tutor":
        lines = [answer.message]
        for source in answer.direct_sources:
            label = "Référence" if language == Language.FR else "Reference"
            lines.append(f"{label} · {_citation(source)}")
        message = "\n\n".join(lines)
        return (
            json.dumps(
                {
                    "status": answer.status,
                    "provider": answer.provider,
                    "tutor_state": answer.tutor_state,
                    "message": message,
                },
                ensure_ascii=False,
            )
            if structured
            else message
        )
    french = language == Language.FR
    citations = (
        list(
            dict.fromkeys(
                [
                    row.source
                    for row in answer.trace
                    if row.attempt == answer.attempts and row.verified and row.source
                ]
                + list(answer.direct_sources)
            )
        )
        if answer.status == "solved"
        else []
    )
    data = asdict(answer)
    data.pop("outcomes")
    if answer.diagnostic is None:
        data.pop("diagnostic")
    data["citations"] = [asdict(source) for source in citations]
    if not trace:
        data.pop("trace")
        data.pop("corrections")
    label = (
        ("Mock — démonstration scénarisée" if french else "Mock — scripted demo")
        if answer.provider == "mock"
        else f"{answer.provider} · {answer.model}"
        if answer.model
        else answer.provider
    )
    data["scripted"] = answer.provider == "mock"
    data["verification"] = {
        "calculation": (
            "unverified"
            if answer.direct
            else "passed"
            if answer.status == "solved"
            else "failed"
            if answer.status == "internal_error"
            else "incomplete"
        ),
        "interpretation": "unverified",
    }
    value = answer.result
    approximate_final = isinstance(value, float) or any(
        row.attempt == answer.attempts
        and row.step == answer.answer_ref
        and row.approximate_inputs
        for row in answer.trace
    )
    approximation = ""
    if isinstance(value, Fraction):
        with localcontext(Context(prec=10)):
            decimal = Decimal(value.numerator) / Decimal(value.denominator)
            data["decimal"] = str(decimal)
            approximation = f" (≈ {decimal}"
            if answer.probability:
                data["percentage"] = str(100 * decimal)
                approximation += f", ≈ {100 * decimal} %"
            approximation += ")"
    data["result_precision"] = (
        "approximate" if approximate_final else "exact" if value is not None else None
    )
    if isinstance(value, float) and answer.probability:
        data["percentage"] = str(100 * value)
        approximation = f" (≈ {100 * value:.10g} %)"
    if structured:
        solution = answer.solution()
        data["solution"] = json.loads(solution.dumps())
        if exercise := exercise_from_answer(answer, solution):
            data["exercise"] = json.loads(exercise.dumps())
            data["exercise_status"] = exercise.status
        if answer.outcomes or answer.answer_ref:
            data["presentation"] = explanation(answer, language, latex=True)
        return json.dumps(data, ensure_ascii=False, default=_fraction, allow_nan=False)
    if not trace or answer.outcomes:
        narrative = explanation(answer, language)
        if not trace:
            label_line = f"{label}\n" if answer.provider == "mock" else ""
            return label_line + narrative
    else:
        narrative = ""
    status = {
        "solved": ("Résolu", "Solved"),
        "unsupported": ("Hors périmètre", "Unsupported"),
        "needs_clarification": ("Précision requise", "Clarification needed"),
        "backend_unavailable": ("Fournisseur indisponible", "Provider unavailable"),
        "resource_limit": ("Limite de ressources", "Resource limit"),
        "internal_error": ("Erreur de calcul", "Calculation error"),
        "validation_failed": ("Échec de validation", "Validation failed"),
    }[answer.status][0 if french else 1]
    assumption = "Hypothèse" if french else "Assumption"
    lines = [
        narrative,
        label,
        answer.question,
        status,
        *(f"{assumption} · {a}" for a in answer.assumptions),
    ]
    if answer.direct:
        lines.append(
            "Réponse directe du modèle : aucun calcul déterministe n’a été exécuté."
            if french
            else "Direct model response: no deterministic calculation was executed."
        )
    if answer.target:
        target = "Événement ou quantité" if french else "Event or quantity"
        lines.append(f"{target} · {answer.target}")
    if answer.modeling_source:
        evidence = "Énoncé" if french else "Question evidence"
        modeling = "Modélisation" if french else "Modeling"
        lines.append(f"{evidence} · {answer.evidence}")
        lines.append(f"{modeling} · {_citation(answer.modeling_source)}")
    if not trace or answer.direct:
        lines.extend(_citation(source) for source in citations)
    for row in answer.trace if trace else ():
        args = (
            json.dumps(row.arguments, default=_fraction)
            if row.arguments is not None
            else ""
        )
        operator = (
            "≈" if isinstance(row.result, float) or row.approximate_inputs else "="
        )
        lines.append(
            f"[{row.attempt}] {row.step} · {row.tool} {args} · "
            f"{row.formula} {operator} {row.error or row.result}"
        )
        if row.source is not None:
            lines.append(f"  {_citation(row.source)}")
        if row.references:
            lines.append(
                "  "
                + ", ".join(
                    f"{path} ← {row.reference_details.get(path, step)}"
                    for path, step in row.references.items()
                )
            )
    if value is not None:
        lines.append(
            "Contrôles numériques validés. Interprétation non vérifiée."
            if french
            else "Numerical checks passed. Interpretation is unverified."
        )
        result = "Résultat" if french else "Result"
        operator = "≈" if approximate_final else "="
        unit = f" {answer.unit}" if answer.unit else ""
        lines.append(
            f"{result} ({answer.answer_ref}) {operator} {value}{unit}{approximation}"
        )
    if answer.message:
        lines.append(answer.message)
    if answer.diagnostic:
        lines.append(json.dumps(answer.diagnostic, ensure_ascii=False))
    output = "\n".join(lines).lstrip("\n")
    return "".join(
        c if c in "\n\t" or c.isprintable() else f"\\u{ord(c):04x}" for c in output
    )
