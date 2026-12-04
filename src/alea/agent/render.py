"""Render only registry results as numerical answers."""

import json
from dataclasses import asdict
from decimal import Context, Decimal, localcontext
from fractions import Fraction

from alea.agent import Answer, Citation


def _fraction(value: object) -> dict[str, int]:
    if isinstance(value, Fraction):
        return {"numerator": value.numerator, "denominator": value.denominator}
    raise TypeError("Unsupported response value")


def _citation(source: Citation) -> str:
    return (
        f"{source.source_id} · {source.file} · "
        f"{source.provenance} [{source.verification}]"
    )


def render(answer: Answer, *, structured: bool) -> str:
    data = asdict(answer)
    label = (
        "Mock — démonstration scénarisée"
        if answer.provider == "mock"
        else answer.provider
    )
    data["scripted"] = answer.provider == "mock"
    data["verification"] = {
        "calculation": (
            "passed"
            if answer.status == "solved"
            else "failed"
            if answer.status == "internal_error"
            else "incomplete"
        ),
        "interpretation": "unverified",
    }
    value = answer.result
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
    if structured:
        return json.dumps(data, ensure_ascii=False, default=_fraction, allow_nan=False)
    lines = [
        label,
        answer.question,
        answer.status,
        *(f"Hypothèse : {a}" for a in answer.assumptions),
    ]
    if answer.modeling_source:
        lines.append(f"Énoncé : « {answer.evidence} »")
        lines.append(f"Modélisation : {_citation(answer.modeling_source)}")
    for row in answer.trace:
        args = (
            json.dumps(row.arguments, default=_fraction)
            if row.arguments is not None
            else ""
        )
        lines.append(
            f"[{row.attempt}] {row.step} · {row.tool} {args} · "
            f"{row.formula} = {row.error or row.result}"
        )
        lines.append(f"  {_citation(row.source)}")
        if row.references:
            lines.append(
                "  "
                + ", ".join(f"{path} ← {step}" for path, step in row.references.items())
            )
    if value is not None:
        lines.append("Contrôles numériques validés. Interprétation non vérifiée.")
        lines.append(f"Résultat ({answer.answer_ref}) = {value}{approximation}")
    if answer.message:
        lines.append(answer.message)
    return "\n".join(lines)
