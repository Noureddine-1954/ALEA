import json
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from alea.agent import solve
from alea.agent.provider import BIASED, LOSS, MEAN, VAR, WIN, MockProvider, Request
from alea.agent.render import render
from alea.cli import main
from alea.config import load_settings
from alea.settings import Backend

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})
STEP = dict(
    id="win",
    tool="uniform_probability",
    source="PROB-UNIFORM-001",
    args={"favorable": 2, "total": 6},
)


def ready(*steps: object, **changes: object) -> str:
    plan = dict(status="ready", answer_ref="win", assumptions=[], steps=steps or [STEP])
    return json.dumps({**plan, **changes})


@pytest.mark.parametrize(
    ("question", "result", "calls"),
    [
        (WIN, Fraction(1, 3), 1),
        (LOSS, Fraction(2, 3), 2),
        (MEAN, Fraction(-1, 3), 3),
        (VAR, Fraction(8, 9), 3),
    ],
)
def test_dice(question: str, result: Fraction, calls: int) -> None:
    answer = solve(question, SETTINGS)
    assert answer.status == "solved" and answer.result == result
    assert answer.attempts == 1 and len(answer.trace) == calls
    assert all(
        c.verified and (c.source is None or c.source.verification == "provisional")
        for c in answer.trace
    )
    packet = json.loads(render(answer, structured=True))
    assert packet["result"] == {
        "numerator": result.numerator,
        "denominator": result.denominator,
    }
    assert ("percentage" in packet) == (question in (WIN, LOSS))
    if question == WIN:
        assert answer.assumptions and "33.333" in render(answer, structured=False)
    if question in (MEAN, VAR):
        assert answer.trace[-1].arguments == {
            "distribution": ((1, Fraction(1, 3)), (-1, Fraction(2, 3)))
        }


@pytest.mark.parametrize(
    "raw",
    [
        "invalid",
        '{"status":"ready","status":"ready"}',
        "[]",
        ready(answer_ref="missing"),
        ready(answer=99),
        ready(status="call_shell"),
        ready(assumptions=[False]),
        ready(STEP, STEP),
        ready({**STEP, "source": "RV-NET-GAIN-001"}),
        ready({**STEP, "source": "unknown"}),
        ready({**STEP, "tool": "factorial"}),
        ready({**STEP, "tool": "run"}),
        ready({**STEP, "args": {"total": 6}}),
        ready(STEP, {**STEP, "id": "two", "args": {"favorable": True, "total": 6}}),
        ready({**STEP, "args": {"favorable": {"ref": "win"}, "total": 6}}),
        ready(
            {**STEP, "args": {"favorable": {"ref": "next"}, "total": 6}},
            {**STEP, "id": "next", "args": {"total": {"ref": "win"}, "favorable": 1}},
        ),
        ready(
            STEP,
            {**STEP, "id": "next", "args": {"total": {"ref": "win"}, "favorable": 1}},
        ),
        ready({**STEP, "args": {"favorable": "2", "total": 6}}),
    ],
)
def test_structural_rejection_precedes_dispatch(raw: str) -> None:
    answer = solve(LOSS, SETTINGS, MockProvider((raw,)))
    assert answer.status == "validation_failed" and not answer.trace
    assert answer.attempts == 1 + SETTINGS.agent.max_retries
    assert answer.message.startswith("structure:") and answer.result is None


def test_corrects_math_failure_and_forwards_feedback() -> None:
    invalid = ready({**STEP, "args": {"favorable": 7, "total": 6}})

    class InspectMock(MockProvider):
        def generate(self, request: Request) -> str:
            if request.attempt == 2:
                assert request.feedback.startswith("mathematics:")
                assert request.previous_response == invalid
            return super().generate(request)

    answer = solve(WIN, SETTINGS, InspectMock((invalid, ready())))
    assert answer.attempts == 2 and answer.result == Fraction(1, 3)
    assert answer.trace[0].error and not answer.trace[0].verified
    assert answer.trace[1].verified


def test_fraction_literal_and_final_step_selection() -> None:
    exact = {"numerator": 1, "denominator": 7}
    other = dict(
        id="complement",
        tool="complement_probability",
        args={"p": exact},
        source="PROB-COMPLEMENT-001",
    )
    answer = solve(
        LOSS, SETTINGS, MockProvider((ready(other, STEP, answer_ref="complement"),))
    )
    assert answer.result == Fraction(6, 7)


@pytest.mark.parametrize(
    ("question", "status", "attempts"),
    [
        (BIASED, "needs_clarification", 1),
        ("", "needs_clarification", 0),
        ("variance", "unsupported", 1),
        ("zzxyyqq", "unsupported", 1),
    ],
)
def test_terminal_outcomes(question: str, status: str, attempts: int) -> None:
    answer = solve(question, SETTINGS)
    assert answer.status == status and answer.attempts == attempts
    assert answer.result is None and not answer.trace


@pytest.mark.parametrize(
    ("key", "value", "question"),
    [
        ("agent.max_plan_steps", "1", VAR),
        ("agent.max_tool_calls", "2", MEAN),
        ("agent.max_response_chars", "10", LOSS),
        ("math.max_count_input", "4", WIN),
        ("agent.max_result_bits", "1", WIN),
        ("rag.context_token_budget", "1", LOSS),
        ("agent.max_argument_depth", "1", VAR),
        ("app.max_question_chars", "2", WIN),
    ],
)
def test_resource_limits(key: str, value: str, question: str) -> None:
    settings = load_settings(
        ROOT / "config/default.toml", environ={}, overrides={key: value}
    )
    answer = solve(question, settings)
    assert answer.status == "resource_limit" and answer.attempts <= 1


def test_cumulative_budget_and_call_cap() -> None:
    invalid = ready({**STEP, "args": {"favorable": 2, "total": 1}})
    provider = MockProvider((invalid, ready()))
    limits = replace(SETTINGS.agent, max_tool_calls=1)
    answer = solve(WIN, replace(SETTINGS, agent=limits), provider)
    assert answer.status == "resource_limit" and len(answer.trace) == 1
    limits = replace(SETTINGS.agent, max_model_calls=1)
    answer = solve(WIN, replace(SETTINGS, agent=limits), provider)
    assert answer.status == "validation_failed" and answer.attempts == 1


def test_assumptions_provider_and_trace_policy() -> None:
    limits = replace(
        SETTINGS.agent, allow_standard_assumptions=False, detailed_trace=False
    )
    settings = replace(SETTINGS, agent=limits)
    assert solve(WIN, settings).status == "needs_clarification"
    assert solve(LOSS, settings).trace[0].arguments is None
    model = replace(settings.model, backend=Backend.LOCAL_LLAMA)
    assert solve(WIN, replace(settings, model=model)).status == "backend_unavailable"


def test_deadline(monkeypatch: pytest.MonkeyPatch) -> None:
    ticks = iter([0, 0, SETTINGS.agent.max_runtime_seconds + 1])
    monkeypatch.setattr("alea.agent.monotonic", lambda: next(ticks))
    answer = solve(WIN, SETTINGS)
    assert answer.status == "resource_limit" and not answer.trace


def test_cli(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["solve", "--format", "json", WIN]) == 0
    packet = json.loads(capsys.readouterr().out)
    assert packet["provider"] == "mock" and packet["scripted"]
    assert main(["solve", BIASED]) == 2
    assert "scénarisée" in capsys.readouterr().out


def test_incorrect_registry_result_fails_verification(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from alea.registry import Tool

    def incorrect(self: Tool, arguments: object, *, limits: object) -> Fraction:
        return Fraction(1, 2)

    monkeypatch.setattr(Tool, "call", incorrect)
    answer = solve(WIN, SETTINGS)
    assert answer.status == "internal_error" and answer.attempts == 1
    assert not answer.trace[0].verified and answer.result is None
