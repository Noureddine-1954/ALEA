"""Provider checks using the same transport and plan validator as solve."""

from dataclasses import asdict, replace
from fractions import Fraction
from time import monotonic

from alea.agent import solve
from alea.agent.http_provider import ChatProvider
from alea.agent.provider import WIN, ProviderError
from alea.mathematics.validation import MathLimitError
from alea.settings import Backend, Settings


def diagnose(settings: Settings) -> dict[str, object]:
    model = settings.model
    report: dict[str, object] = {
        "provider": model.backend,
        "model": model.id,
        "structured_output": model.structured_output,
        "live": model.backend != Backend.MOCK,
    }
    if model.backend == Backend.MOCK:
        answer = solve(WIN, settings)
        report.update(status=answer.status, connectivity="offline", schema="mock")
        return report
    provider = ChatProvider(settings)
    started = monotonic()
    try:
        models = provider.list_models()
    except (ProviderError, MathLimitError) as error:
        report.update(model_listing="unavailable", model_listing_message=str(error))
    else:
        report.update(model_listing="listed" if model.id in models else "not_listed")
    report["model_listing_seconds"] = monotonic() - started
    once = replace(settings, agent=replace(settings.agent, max_model_calls=1))
    answer = solve(WIN, once, provider)
    passed = answer.status == "solved" and answer.result == Fraction(1, 3)
    report.update(
        status=answer.status
        if passed or answer.status != "solved"
        else "smoke_mismatch",
        fixture_matches=passed,
        message=answer.message,
        plan_valid=bool(answer.valid_plans),
        connectivity="confirmed" if answer.status == "solved" else "unconfirmed",
        schema=(
            "valid_response"
            if answer.valid_plans and model.structured_output == "json_schema"
            else "not_confirmed"
        ),
        calls=[asdict(call) for call in provider.calls],
    )
    return report
