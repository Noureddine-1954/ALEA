"""Provider checks using the same transport and plan validator as solve."""

from dataclasses import asdict, replace
from fractions import Fraction
from time import monotonic

from alea.agent import solve
from alea.agent.http_provider import AuthenticationError, ChatProvider
from alea.agent.provider import WIN, ProviderError
from alea.mathematics.validation import MathLimitError
from alea.settings import Backend, Settings


def diagnose(settings: Settings, *, auth_only: bool = False) -> dict[str, object]:
    model = settings.model
    report: dict[str, object] = {
        "provider": model.backend,
        "model": model.id,
        "structured_output": model.structured_output,
        "live": model.backend != Backend.MOCK,
    }
    if model.backend == Backend.MOCK:
        if auth_only:
            return {
                **report,
                "status": "backend_unavailable",
                "connectivity": "offline",
            }
        answer = solve(WIN, settings)
        report.update(status=answer.status, connectivity="offline", schema="mock")
        return report
    provider = ChatProvider(settings)
    started = monotonic()
    try:
        if model.backend == Backend.OLLAMA:
            installed = provider.ollama_models()
            digest = installed.get(model.id)
            report["model_digest"] = digest
            models = (
                tuple(installed)
                if not model.revision or model.revision == digest
                else ()
            )
        else:
            models = provider.list_models()
    except AuthenticationError as error:
        return {
            **report,
            "status": "backend_unavailable",
            "authentication": "failed",
            "message": str(error),
            "diagnostic": error.diagnostic,
            "model_listing_seconds": monotonic() - started,
        }
    except (ProviderError, MathLimitError) as error:
        report.update(model_listing="unavailable", model_listing_message=str(error))
        if isinstance(error, ProviderError):
            report["diagnostic"] = error.diagnostic
    else:
        report.update(model_listing="listed" if model.id in models else "not_listed")
        if model.id not in models:
            report["model_listing_message"] = (
                "Check ollama list, model.id and the requested digest."
                if model.backend == Backend.OLLAMA
                else "Check the model ID and credential access."
            )
    report["model_listing_seconds"] = monotonic() - started
    if auth_only:
        return {
            **report,
            "status": "solved"
            if report["model_listing"] == "listed"
            else "backend_unavailable",
        }
    once = replace(settings, agent=replace(settings.agent, max_model_calls=1))
    answer = solve(WIN, once, provider)
    passed = answer.status == "solved" and answer.result == Fraction(1, 3)
    report.update(
        status=answer.status
        if passed or answer.status != "solved"
        else "smoke_mismatch",
        fixture_matches=passed,
        message=answer.message,
        diagnostic=answer.diagnostic,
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
