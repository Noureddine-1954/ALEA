"""Test Chat Completions without opening any sockets."""

import json
from dataclasses import replace
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from alea.agent import solve
from alea.agent.http_provider import ChatProvider
from alea.agent.provider import BIASED, LOSS, WIN, Request
from alea.cli import main
from alea.config import load_settings
from alea.retrieval import retrieve
from alea.settings import Settings

ROOT = Path(__file__).resolve().parents[1]
LOCAL = load_settings(ROOT / "config/default.toml", profile="local", environ={})
REMOTE = load_settings(
    ROOT / "config/default.toml",
    profile="remote",
    environ={"ALEA_MODEL__SEND_SEED": "false"},
    overrides={
        "model.id": "served-model",
        "model.base_url": "https://model.example/v1",
        "remote.allow_network": "true",
        "model.billable": "false",
    },
)
PLAN = {
    "status": "ready",
    "assumptions": [],
    "steps": [
        {
            "id": "win",
            "tool": "uniform_probability",
            "source": "PROB-UNIFORM-001",
            "args": {"favorable": 2, "total": 6},
        },
        {
            "id": "lose",
            "tool": "complement_probability",
            "source": "PROB-COMPLEMENT-001",
            "args": {"p": {"ref": "win"}},
        },
    ],
    "answer_ref": "lose",
}


def response(content: str, finish: str = "stop", status: int = 200) -> MagicMock:
    packet = {"choices": [{"finish_reason": finish, "message": {"content": content}}]}
    http = MagicMock()
    http.status = status
    http.__enter__.return_value = http
    http.read1.side_effect = [json.dumps(packet).encode(), b""]
    return http


def mock_connection(
    monkeypatch: pytest.MonkeyPatch, settings: Settings, *responses: MagicMock
) -> MagicMock:
    factory = MagicMock()
    factory.return_value.getresponse.side_effect = responses
    transport = (
        "HTTPSConnection"
        if settings.model.base_url.startswith("https")
        else ("HTTPConnection")
    )
    monkeypatch.setattr(f"alea.agent.http_provider.http.client.{transport}", factory)
    return factory


@pytest.mark.parametrize("settings", [LOCAL, REMOTE], ids=["local", "remote"])
def test_http_plan(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    local = settings is LOCAL
    content = json.dumps({"plan": PLAN} if local else PLAN)
    factory = mock_connection(monkeypatch, settings, response(content))
    monkeypatch.setenv(settings.model.api_key_env, "test-token")
    answer = solve(LOSS, settings)
    assert answer.status == "solved"
    assert str(answer.result) == "2/3"
    assert str(answer.trace[-1].arguments) == "{'p': Fraction(1, 3)}"
    sent = factory.return_value.request.call_args
    assert sent.args == ("POST", "/v1/chat/completions")
    assert sent.kwargs["headers"]["Authorization"] == "Bearer test-token"
    packet = json.loads(sent.kwargs["body"])
    assert packet["model"] == settings.model.id
    assert packet["max_tokens"] == settings.model.max_output_tokens
    assert "seed" in packet if local else "seed" not in packet
    if local:
        schema = packet["response_format"]["json_schema"]
        assert schema["strict"]
        assert schema["schema"]["required"] == ["plan"]
        assert packet["chat_template_kwargs"] == {"enable_thinking": False}
    else:
        assert "response_format" not in packet and "chat_template_kwargs" not in packet
    assert "test-token" not in str(answer)


@pytest.mark.parametrize("terminated", [True, False])
def test_conversation_decodes_real_sse_shape_before_plan_validation(
    terminated: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    from alea.conversation import Turn

    settings = replace(REMOTE, model=replace(REMOTE.model, stream_conversation=True))
    encoded = json.dumps(PLAN)
    packets = [
        {"choices": [{"delta": {"content": encoded[:25]}, "finish_reason": None}]},
        {"choices": [{"delta": {"content": encoded[25:]}, "finish_reason": None}]},
        {"choices": [{"delta": {}, "finish_reason": "stop"}]},
    ]
    lines = [
        line
        for packet in packets
        for line in (f"data: {json.dumps(packet)}\n".encode(), b"\n")
    ]
    http = response("")
    http.getheader.return_value = "text/event-stream; charset=utf-8"
    http.readline.side_effect = (
        [*lines, b"data: [DONE]\n", b"\n"]
        if terminated
        else [
            *lines,
            b"",
        ]
    )
    factory = mock_connection(monkeypatch, settings, http)
    stages: list[str] = []
    answer = solve(LOSS, settings, history=(Turn(WIN, "1/3"),), progress=stages.append)
    call = factory.return_value.request.call_args
    assert call.kwargs["headers"]["Accept"] == "text/event-stream"
    packet = json.loads(call.kwargs["body"])
    assert packet["stream"] is True
    context = json.loads(packet["messages"][1]["content"])
    assert context["previous_turns"] == [{"question": WIN, "summary": "1/3"}]
    assert stages[:3] == ["retrieval", "planning", "receiving"]
    if terminated:
        assert answer.status == "solved" and str(answer.result) == "2/3"
        assert stages[-2:] == ["validation", "calculation"]
    else:
        assert answer.status == "backend_unavailable" and not answer.trace


def test_corrects_truncation_and_invalid_plan(monkeypatch: pytest.MonkeyPatch) -> None:
    factory = mock_connection(
        monkeypatch,
        REMOTE,
        response('{"status"', finish="length"),
        response('{"status":"ready","steps":[]}'),
        response(json.dumps(PLAN)),
    )
    answer = solve(LOSS, REMOTE)
    assert answer.status == "solved" and answer.attempts == 3
    assert "truncated" in answer.corrections[0]
    request = factory.return_value.request.call_args_list[2]
    context = json.loads(json.loads(request.kwargs["body"])["messages"][1]["content"])
    assert context["correction"]["feedback"].startswith("structure:")
    assert context["correction"]["previous_response"] == '{"status":"ready","steps":[]}'


@pytest.mark.parametrize("recoverable", [True, False])
def test_http_400_diagnostics_do_not_echo_private_provider_error(
    recoverable: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    code = "json_validate_failed" if recoverable else "unsupported_parameter"
    bad = response("", status=400)
    bad.read.return_value = json.dumps(
        {
            "error": {
                "type": "invalid_request_error",
                "code": code,
                "message": "Rejected private exercise and token secret-123",
                "failed_generation": "Private model output" * 400,
            }
        }
    ).encode()
    factory = mock_connection(monkeypatch, REMOTE, bad, response(json.dumps(PLAN)))
    answer = solve(LOSS, REMOTE)
    assert answer.diagnostic is not None
    assert answer.diagnostic["http_status"] == 400 and answer.diagnostic["code"] == code
    assert answer.diagnostic["type"] == "invalid_request_error"
    assert "secret-123" not in str(answer) and "Private model output" not in str(answer)
    if recoverable:
        assert factory.call_count == 2 and answer.status == "solved"
        body = factory.return_value.request.call_args.kwargs["body"]
        context = json.loads(json.loads(body)["messages"][1]["content"])
        assert "shorter JSON" in context["correction"]["feedback"]
    else:
        factory.assert_called_once()
        assert answer.status == "backend_unavailable"


def test_exhausts_retry_budget(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = replace(REMOTE, agent=replace(REMOTE.agent, max_retries=1))
    factory = mock_connection(
        monkeypatch, settings, response("broken"), response("still broken")
    )
    answer = solve(LOSS, settings)
    assert answer.status == "validation_failed" and len(answer.corrections) == 2
    assert not answer.trace and factory.call_count == 2


@pytest.mark.parametrize(
    ("status", "message"),
    [
        (401, "authentication"),
        (403, "authentication"),
        (400, "structured-output support"),
        (302, "HTTP 302"),
    ],
)
def test_http_failures(
    status: int, message: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory = mock_connection(monkeypatch, LOCAL, response("secret", status=status))
    answer = solve(WIN, LOCAL)
    assert answer.status == "backend_unavailable"
    assert message in answer.message and "secret" not in answer.message
    assert factory.call_count == 1
    factory.return_value.close.assert_called_once()


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (TimeoutError("secret"), "timed out"),
        (ConnectionRefusedError("secret"), "connection failed"),
    ],
)
def test_transport_errors(
    failure: OSError, message: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory = mock_connection(monkeypatch, REMOTE)
    factory.return_value.request.side_effect = failure
    answer = solve(WIN, REMOTE)
    assert answer.status == "backend_unavailable"
    assert message in answer.message and "secret" not in answer.message
    assert factory.call_count == 1


def test_remote_permissions_and_offline_mock(monkeypatch: pytest.MonkeyPatch) -> None:
    factory = mock_connection(monkeypatch, REMOTE)
    paid = replace(REMOTE, model=replace(REMOTE.model, billable=True))
    offline = replace(REMOTE, remote=replace(REMOTE.remote, allow_network=False))
    assert "allow_paid_requests" in solve(WIN, paid).message
    assert "allow_network" in solve(WIN, offline).message
    assert solve(WIN, load_settings(environ={})).status == "solved"
    factory.assert_not_called()


def test_cli_session(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr("sys.stdin", StringIO(f"{BIASED}\n{WIN}\n/quit\n{WIN}\n"))
    assert main(["interactive", "--format", "json"]) == 0
    out = capsys.readouterr()
    rows = [json.loads(line) for line in out.out.splitlines()]
    assert [row["status"] for row in rows] == ["needs_clarification", "solved"]
    assert rows[1]["citations"] and "trace" not in rows[1]
    assert not out.err


def test_cli_english_and_interruption(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        main(
            [
                "solve",
                "--demo",
                "arrangements",
                "--set",
                "app.language",
                "en",
            ]
        )
        == 0
    )
    result = capsys.readouterr().out
    assert "the exact result is 336" in result and "Order matters" in result
    assert "COMB-ARRANGEMENT-001" not in result
    assert main(["solve", "--demo", "arrangements", "--trace"]) == 0
    assert "COMB-ARRANGEMENT-001" in capsys.readouterr().out
    interrupted = MagicMock()
    interrupted.isatty.return_value = True
    interrupted.readline.side_effect = KeyboardInterrupt
    monkeypatch.setattr("sys.stdin", interrupted)
    assert main([]) == 130
    assert "ALEA" in capsys.readouterr().err


def test_profile_overrides(tmp_path: Path) -> None:
    config = tmp_path / "config.toml"
    config.write_text('[model]\nprompt_path = "prompts/custom.txt"\n')
    settings = load_settings(
        config,
        environ={"ALEA_MODEL__STRUCTURED_OUTPUT": "json_object"},
        overrides={"model.send_seed": "true", "model.request_timeout_seconds": "9"},
    )
    assert settings.model.prompt_path == str(tmp_path / "prompts/custom.txt")
    assert settings.model.structured_output == "json_object"
    assert settings.model.send_seed and settings.model.request_timeout_seconds == 9


def test_json_object_mode_and_response_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    from alea.settings import StructuredOutput

    settings = replace(
        REMOTE,
        model=replace(REMOTE.model, structured_output=StructuredOutput.JSON_OBJECT),
    )
    factory = mock_connection(monkeypatch, settings, response(json.dumps(PLAN)))
    assert solve(LOSS, settings).status == "solved"
    payload = json.loads(factory.return_value.request.call_args.kwargs["body"])
    assert payload["response_format"] == {"type": "json_object"}
    limited = replace(
        settings, model=replace(settings.model, max_http_response_bytes=8)
    )
    mock_connection(monkeypatch, limited, response(json.dumps(PLAN)))
    answer = solve(LOSS, limited)
    assert answer.status == "resource_limit" and not answer.trace


def test_retry_after_respects_explicit_rate_limit_budget(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = replace(REMOTE, model=replace(REMOTE.model, rate_limit_retries=1))
    rejected = response("unavailable", status=429)
    rejected.getheader.return_value = "1"
    waits: list[float] = []
    monkeypatch.setattr("alea.agent.http_provider.sleep", waits.append)
    factory = mock_connection(
        monkeypatch, settings, rejected, response(json.dumps(PLAN))
    )
    answer = solve(LOSS, settings)
    assert answer.status == "solved"
    assert factory.call_count == 2 and len(waits) == 1 and 1 <= waits[0] <= 1.25
    assert answer.attempts == 1


def test_rate_limit_without_eligible_retry_is_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = replace(REMOTE, model=replace(REMOTE.model, rate_limit_retries=1))
    rejected = response("secret", status=429)
    rejected.getheader.return_value = "999"
    factory = mock_connection(monkeypatch, settings, rejected)
    answer = solve(LOSS, settings)
    assert answer.status == "backend_unavailable"
    assert "429" in answer.message and "secret" not in answer.message
    factory.assert_called_once()


@pytest.mark.parametrize("status", [401, 403])
def test_authentication_diagnosis_stops_without_generation(
    status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    from alea.diagnostics import diagnose

    settings = replace(REMOTE, model=replace(REMOTE.model, rate_limit_retries=2))
    monkeypatch.setenv(settings.model.api_key_env, "test-secret")
    factory = mock_connection(
        monkeypatch, settings, response("test-secret", status=status)
    )
    report = diagnose(settings)
    assert report["authentication"] == "failed"
    assert settings.model.api_key_env in str(report["message"])
    assert "test-secret" not in str(report)
    factory.assert_called_once()
    assert factory.return_value.request.call_args.args == ("GET", "/v1/models")


def test_groq_auth_probe_requires_a_local_credential(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from alea.diagnostics import diagnose

    settings = load_settings(
        profile="groq", environ={}, overrides={"remote.allow_network": "true"}
    )
    monkeypatch.delenv(settings.model.api_key_env, raising=False)
    factory = mock_connection(monkeypatch, settings)
    report = diagnose(settings, auth_only=True)
    assert report["authentication"] == "failed"
    factory.assert_not_called()


def test_retry_wait_is_recorded_separately_from_inference(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from alea.agent.http_provider import ChatProvider

    settings = replace(REMOTE, model=replace(REMOTE.model, rate_limit_retries=1))
    elapsed = 0.0

    def delay(seconds: float) -> None:
        nonlocal elapsed
        elapsed += seconds

    rejected = response("", status=429)
    rejected.getheader.return_value = "2"
    mock_connection(monkeypatch, settings, rejected, response("{}"))
    monkeypatch.setattr("alea.agent.http_provider.monotonic", lambda: elapsed)
    monkeypatch.setattr("alea.agent.http_provider.sleep", delay)
    provider = ChatProvider(settings)
    original = ChatProvider._request

    def request(
        self: ChatProvider,
        method: str,
        resource: str,
        timeout: float,
        body: bytes | None = None,
    ) -> bytes:
        delay(0.25)
        return original(self, method, resource, timeout, body)

    monkeypatch.setattr(ChatProvider, "_request", request)
    assert provider.complete("Respond in JSON", "Exercise", {}) == "{}"
    [call] = provider.calls
    assert call.seconds == pytest.approx(0.5)
    assert 2 <= call.retry_wait_seconds <= 2.25
    assert call.transport_attempts == 2


def test_repeated_generation_rejection_does_not_resend_same_correction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    bad = response("", status=400)
    bad.read.return_value = b'{"error":{"code":"json_validate_failed"}}'
    factory = mock_connection(monkeypatch, REMOTE, bad, bad)
    answer = solve(LOSS, REMOTE)
    assert answer.status == "validation_failed"
    assert factory.call_count == 2
    assert answer.diagnostic is not None
    assert answer.diagnostic["code"] == "json_validate_failed"


def test_gateway_sends_no_client_credential(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_settings(
        profile="gateway",
        environ={},
        overrides={
            "model.base_url": "https://gateway.example/v1",
            "model.api_key_env": "GROQ_API_KEY",
        },
    )
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-groq-credential")
    monkeypatch.setenv("ALEA_API_KEY", "synthetic-other-credential")
    factory = mock_connection(monkeypatch, settings, response(json.dumps(PLAN)))
    answer = solve(LOSS, settings)
    assert answer.status == "solved"
    kwargs = factory.return_value.request.call_args.kwargs
    assert "Authorization" not in kwargs["headers"]
    packet = json.loads(kwargs["body"])
    assert packet["response_format"] == {"type": "json_object"}
    assert "credential" not in kwargs["body"].decode()


def test_unconfigured_gateway_never_falls_back_to_mock(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = load_settings(
        default_profile="gateway",
        environ={},
        overrides={"model.base_url": ""},
    )
    factory = mock_connection(monkeypatch, settings)
    answer = solve(LOSS, settings)
    assert answer.status == "backend_unavailable"
    assert "gateway" in answer.message and "deployed endpoint" in answer.message
    factory.assert_not_called()


def test_daily_quota_reports_recovery_without_retrying(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = replace(REMOTE, model=replace(REMOTE.model, rate_limit_retries=1))
    rejected = response("", status=429)
    rejected.getheader.return_value = "72000"
    factory = mock_connection(monkeypatch, settings, rejected)
    answer = solve(LOSS, settings)
    assert answer.status == "backend_unavailable"
    assert "Retry in 72000 seconds" in answer.message
    assert answer.diagnostic is not None
    assert answer.diagnostic["retry_after_seconds"] == 72_000
    factory.assert_called_once()


def test_native_ollama_schema_and_accounting(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_settings(profile="ollama", environ={})
    provider = ChatProvider(settings)

    def native_request(
        self: ChatProvider,
        method: str,
        resource: str,
        timeout: float,
        body: bytes | None = None,
    ) -> bytes:
        assert method == "POST" and resource == "/api/chat"
        assert body is not None
        payload = json.loads(body)
        assert payload["think"] is False and payload["stream"] is False
        assert payload["format"] == {"type": "object"}
        assert payload["options"]["num_ctx"] == 8192
        assert payload["options"]["num_predict"] == 1024
        assert payload["options"]["num_thread"] == settings.model.threads
        assert "reasoning_effort" not in payload and "max_tokens" not in payload
        return json.dumps(
            {
                "done": True,
                "done_reason": "stop",
                "model": "qwen3.5:4b",
                "message": {"content": "{}"},
                "prompt_eval_count": 21,
                "eval_count": 8,
                "eval_duration": 2_000_000_000,
            }
        ).encode()

    monkeypatch.setattr(ChatProvider, "_request", native_request)
    assert provider.complete("system", "question", {"type": "object"}) == "{}"
    [call] = provider.calls
    assert (call.prompt_tokens, call.completion_tokens) == (21, 8)
    assert call.generation_tokens_per_second == 4


def test_ollama_tags_exclude_cloud_aliases(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = load_settings(profile="ollama", environ={})

    def tags(self: ChatProvider, method: str, resource: str, timeout: float) -> bytes:
        assert (method, resource, timeout) == ("GET", "/api/tags", 1)
        return (
            b'{"models":[{"name":"qwen3.5:4b","digest":"local-digest"},'
            b'{"name":"workshop:latest","digest":"alias","remote_model":"cloud"}]}'
        )

    monkeypatch.setattr(ChatProvider, "_request", tags)
    assert ChatProvider(settings).ollama_models(timeout=1) == {
        "qwen3.5:4b": "local-digest"
    }


def test_compact_ollama_notes_preserve_formula_and_resource_mask(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = load_settings(profile="ollama", environ={})
    context = retrieve(WIN, settings.rag)
    assert context.hits and all(hit.concept.formula for hit in context.hits)
    complete = MagicMock(return_value='{"plan":{}}')
    monkeypatch.setattr(ChatProvider, "complete", complete)
    for include_notes in (True, False):
        provider = ChatProvider(settings, include_notes=include_notes)
        assert provider.generate(Request(WIN, context, 1, "")) == "{}"
        instructions, content, *_ = complete.call_args.args
        assert instructions.startswith("Return ALEA JSON.")
        notes = json.loads(content)["notes"]
        assert notes == (
            [
                {
                    "id": hit.concept.source_id,
                    "title": hit.concept.title,
                    "verification": hit.concept.verification,
                    "applicability": hit.concept.applicability,
                    "formula": hit.concept.formula,
                }
                for hit in context.hits
            ]
            if include_notes
            else []
        )


def test_explicit_counting_uses_local_validated_execution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = replace(REMOTE, agent=replace(REMOTE.agent, deterministic_counting=True))
    question = (
        "How many unordered combinations of 3 from 12 distinct objects "
        "without replacement?"
    )
    factory = mock_connection(monkeypatch, settings)
    answer = solve(question, settings)
    assert answer.result == 220
    assert answer.attempts == 1
    assert answer.solution().provider == "deterministic"
    assert answer.solution().steps[0].attempt == 1
    factory.assert_not_called()


def test_daily_quota_does_not_retry(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = replace(REMOTE, model=replace(REMOTE.model, rate_limit_retries=2))
    rejected = response("", status=429)
    rejected.getheader.return_value = "1"
    rejected.read.return_value = b'{"error":{"message":"Tokens per day exceeded"}}'
    factory = mock_connection(monkeypatch, settings, rejected)
    answer = solve(LOSS, settings)
    assert answer.status == "backend_unavailable"
    factory.assert_called_once()


def test_groq_low_effort_uses_direct_capability(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = load_settings(
        profile="groq",
        environ={},
        overrides={"model.reasoning_effort": "low", "model.max_output_tokens": "256"},
    )
    envelope = {
        "choices": [{"message": {"content": "{}"}, "finish_reason": "stop"}],
        "usage": {
            "prompt_tokens": 100,
            "completion_tokens": 20,
            "completion_tokens_details": {"reasoning_tokens": 10},
        },
    }

    def request(
        self: ChatProvider,
        method: str,
        resource: str,
        timeout: float,
        body: bytes | None = None,
    ) -> bytes:
        assert body is not None
        payload = json.loads(body)
        assert payload["reasoning_effort"] == "low"
        assert payload["max_tokens"] == 256
        assert payload["stream"] is False
        return json.dumps(envelope).encode()

    monkeypatch.setattr(ChatProvider, "_request", request)
    provider = ChatProvider(settings)
    assert provider.complete("system", "exercise", {}) == "{}"
    [call] = provider.calls
    assert call.reasoning_tokens == 10
