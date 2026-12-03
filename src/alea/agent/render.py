"""Render only registry results as numerical answers."""

import json
from dataclasses import asdict
from decimal import Context, Decimal, localcontext
from fractions import Fraction

from alea.agent import Answer


def _fraction(value: object) -> dict[str, int]:
    if isinstance(value, Fraction):
        return {"numerator": value.numerator, "denominator": value.denominator}
    raise TypeError("Unsupported response value")


def render(answer: Answer, *, structured: bool) -> str:
    data = asdict(answer)
    label = (
        "Mock — démonstration scénarisée"
        if answer.provider == "mock"
        else answer.provider
    )
    data["scripted"] = answer.provider == "mock"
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
        lines.append(
            f"  {row.source.source_id} · {row.source.file} · "
            f"{row.source.provenance} [{row.source.verification}]"
        )
    if value is not None:
        lines.append("Contrôles numériques validés.")
        lines.append(f"Résultat ({answer.answer_ref}) = {value}{approximation}")
    if answer.message:
        lines.append(answer.message)
    return "\n".join(lines)
