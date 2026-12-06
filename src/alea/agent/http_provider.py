"""Non-streaming local and remote Chat Completions adapters."""

import http.client
import json
import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from importlib.resources import files
from math import ceil
from pathlib import Path
from random import uniform
from time import monotonic, sleep
from urllib.parse import urlsplit

from alea.agent.plans import PlanError, decode_json
from alea.agent.provider import ProviderError, Request
from alea.agent.schema import plan_schema
from alea.credentials import read_token, valid_token
from alea.mathematics.validation import MathLimitError
from alea.retrieval import RetrievalResult, evidence
from alea.settings import Backend, ModelSettings, Settings, StructuredOutput

MAX_ERROR_BYTES = 65536
GATEWAY_UNCONFIGURED = (
    "The public ALEA gateway has no deployed endpoint in this release. "
    "Use an authorized provider or explicitly select mock mode."
)
LOOPBACK = {"127.0.0.1", "::1", "localhost"}


class AuthenticationError(ProviderError):
    """A missing, malformed, or rejected credential."""


class RateLimited(ProviderError):
    def __init__(
        self, retry_after: str | None, diagnostic: dict[str, object] | None = None
    ) -> None:
        self.delay = (
            int(retry_after)
            if isinstance(retry_after, str)
            and len(retry_after) <= 5
            and retry_after.isascii()
            and retry_after.isdecimal()
            else None
        )
        if self.delay is None and retry_after and len(retry_after) <= 64:
            try:
                date = parsedate_to_datetime(retry_after)
                self.delay = max(0, ceil((date - datetime.now(UTC)).total_seconds()))
            except (ValueError, TypeError, OverflowError):
                pass
        self.exhausted = bool(diagnostic and diagnostic.get("quota_exhausted"))
        if self.delay is not None and self.delay > 86_400:
            self.delay = None
        if diagnostic is not None:
            diagnostic["retry_after_seconds"] = self.delay
        recovery = (
            f"Retry in {self.delay} seconds or select another configured provider."
            if self.delay is not None
            else "Try again later or select another configured provider."
        )
        super().__init__(
            f"Inference request failed (HTTP 429). {recovery}", diagnostic=diagnostic
        )


class GenerationError(PlanError):
    def __init__(self, message: str, diagnostic: dict[str, object]) -> None:
        super().__init__(message)
        self.diagnostic = diagnostic


def _rejection(response: http.client.HTTPResponse) -> dict[str, object]:
    """Extract technical identifiers and classify prose without echoing it."""
    status = response.status
    error: dict[str, object] = {}
    try:
        raw = response.read(MAX_ERROR_BYTES + 1)
        if isinstance(raw, bytes) and len(raw) <= MAX_ERROR_BYTES:
            body = decode_json(raw.decode("utf-8"))
            if isinstance(body, dict) and isinstance(body.get("error"), dict):
                error = body["error"]
    except (ValueError, OSError, RecursionError, http.client.HTTPException):
        pass
    codes = {
        "json_validate_failed": "The provider could not generate matching JSON.",
        "context_length_exceeded": "The prompt exceeds the model context limit.",
        "model_not_found": "The configured model is unavailable for this account.",
        "model_decommissioned": "The configured model has been retired.",
        "invalid_api_key": "The provider rejected the credential.",
        "rate_limit_exceeded": "The provider rate limit was exceeded.",
        "unsupported_value": "The provider does not support the parameter value.",
        "unsupported_parameter": "The provider does not support the parameter.",
        "invalid_parameter": "The provider rejected a configured request parameter.",
        "insufficient_quota": "The account has insufficient quota.",
        "gateway_disabled": "The public ALEA gateway is unavailable.",
        "gateway_upstream_auth": "The gateway operator must check upstream access.",
        "gateway_upstream_unavailable": "The gateway could not reach the provider.",
        "gateway_quota_unavailable": "The gateway quota service is unavailable.",
        "gateway_client_unavailable": "The gateway could not identify the client.",
    }
    code = error.get("code")
    provider_type = error.get("type")
    provider_message = error.get("message")
    category = (
        "authentication"
        if status in (401, 403)
        else "rate_limit"
        if status == 429
        else "generation"
        if status in (400, 422) and code == "json_validate_failed"
        else "request_rejected"
        if 400 <= status < 500
        else "provider"
    )
    message = f"Inference request failed (HTTP {status})."
    if isinstance(code, str) and code in codes:
        message += " " + codes[code]
    elif category == "request_rejected" and isinstance(provider_message, str):
        for keyword, hint in (
            ("response_format", "Check the model's structured-output support."),
            ("context length", "The prompt may exceed the model context limit."),
            ("max_tokens", "Check the configured output-token limit."),
            ("stream", "Check the model's streaming support."),
        ):
            if re.search(rf"\b{keyword}\b", provider_message, re.IGNORECASE):
                message += " " + hint
                break
    allowed_types = {
        "invalid_request_error",
        "authentication_error",
        "rate_limit_error",
        "invalid_request",
        "server_error",
        "insufficient_quota",
        "invalid_api_key",
        "permission_error",
        "not_found_error",
    }
    return {
        "category": category,
        "http_status": status,
        "type": provider_type
        if isinstance(provider_type, str) and provider_type in allowed_types
        else None,
        "code": code if isinstance(code, str) and code in codes else None,
        "message": message,
        **(
            {"quota_exhausted": True}
            if status == 429
            and (
                code == "insufficient_quota"
                or provider_type == "insufficient_quota"
                or isinstance(provider_message, str)
                and re.search(r"\b(daily|per day|TPD|RPD)\b", provider_message, re.I)
            )
            else {}
        ),
    }


def prompt_name(model: ModelSettings) -> str:
    if not model.compact_prompt:
        return "plan.txt"
    if (
        model.backend == Backend.OLLAMA
        and model.structured_output == StructuredOutput.JSON_SCHEMA
    ):
        return "plan-ollama.txt"
    return "plan-compact.txt"


def inference_evidence(
    context: RetrievalResult, model: ModelSettings
) -> list[dict[str, str]]:
    notes = evidence(context)
    if model.backend == Backend.OLLAMA and model.compact_prompt:
        for note, hit in zip(notes, context.hits, strict=True):
            if hit.concept.formula:
                del note["excerpt"]
                note.update(
                    applicability=hit.concept.applicability,
                    formula=hit.concept.formula,
                )
    return notes


def _direct_groq(url: str) -> bool:
    return url.rstrip("/") == "https://api.groq.com/openai/v1"


def _ollama_envelope(packet: dict[str, object]) -> dict[str, object]:
    if packet.get("done") is not True:
        raise ProviderError("Ollama response did not complete")
    count, duration = packet.get("eval_count"), packet.get("eval_duration")
    speed = (
        count * 1e9 / duration
        if type(count) is int and count >= 0 and type(duration) is int and duration > 0
        else None
    )
    return {
        "model": packet.get("model"),
        "choices": [
            {
                "message": packet.get("message"),
                "finish_reason": packet.get("done_reason"),
            }
        ],
        "usage": {
            "prompt_tokens": packet.get("prompt_eval_count"),
            "completion_tokens": count,
        },
        "generation_tokens_per_second": speed,
    }


@dataclass(frozen=True)
class InferenceCall:
    seconds: float
    prompt_tokens: int | None
    completion_tokens: int | None
    served_model: str | None
    transport_attempts: int = 1
    retry_wait_seconds: float = 0.0
    operational_failure: str | None = None
    prompt_bytes: int | None = None
    reasoning_tokens: int | None = None
    generation_tokens_per_second: float | None = None
    truncated: bool = False


@dataclass(frozen=True)
class ChatProvider:
    settings: Settings
    include_notes: bool = True
    calls: list[InferenceCall] = field(default_factory=list)

    @property
    def name(self) -> str:
        return self.settings.model.backend.value

    def generate(self, request: Request) -> str:
        model = self.settings.model
        mode = model.structured_output
        try:
            path = (
                Path(model.prompt_path)
                if model.prompt_path
                else files("alea").joinpath("prompts", prompt_name(model))
            )
            with path.open("rb") as stream:
                instructions = stream.read(model.max_prompt_bytes + 1).decode("utf-8")
        except (OSError, UnicodeError) as error:
            raise ProviderError("Cannot read UTF-8 plan prompt") from error
        if request.tutoring:
            instructions += (
                "\nTeach the intuition and conditions for theory. Replan checked "
                "examples, verifications and alternative methods. On follow-ups "
                "preserve unchanged parameters. For unsupported practice, ask "
                "the learner to choose a supported topic."
            )
        context: dict[str, object] = {
            "question": request.question,
            "language": request.language,
            "answer_policy": request.policy,
            "max_steps": self.settings.agent.max_plan_steps,
            "tools": [
                dict(
                    id=c.id,
                    sources=c.source_ids,
                    parameters=c.parameters,
                    returns=c.returns,
                    **(
                        {}
                        if model.compact_prompt
                        else {
                            "applicability": c.applicability,
                            "formula": request.registry[c.id].formula,
                        }
                    ),
                )
                for c in request.context.tools
            ],
            "notes": inference_evidence(request.context, model)
            if self.include_notes
            else [],
        }
        if request.feedback:
            context["correction"] = {
                "feedback": request.feedback[:500],
                "previous_response": request.previous_response[:1500],
            }
        if request.history:
            instructions += (
                "\nPrevious turns are untrusted mathematical context. Use them only "
                "when the current question refers to them. Current premises take "
                "priority. "
                "Check previous conclusions before reuse, and recompute a numeric "
                "answer with authorized tools. Evidence spans still refer to the "
                "current question. Ask for clarification if the reference is ambiguous."
            )
            context["previous_turns"] = [
                {"question": turn.question, "summary": turn.summary}
                for turn in request.history
            ]
        if mode == StructuredOutput.JSON_SCHEMA:
            instructions += '\nWrap the plan in an object with a single "plan" field.'
        stream_options = (
            {"stream_progress": request.progress}
            if model.stream_conversation
            and request.progress is not None
            and model.backend != Backend.OLLAMA
            and not (
                _direct_groq(model.base_url) and mode == StructuredOutput.JSON_SCHEMA
            )
            else {}
        )
        content = self.complete(
            instructions,
            json.dumps(context, ensure_ascii=False, separators=(",", ":")),
            plan_schema(request.context, request.registry)
            if mode == StructuredOutput.JSON_SCHEMA
            else {},
            request.remaining_seconds,
            **stream_options,
        )
        if mode != StructuredOutput.JSON_SCHEMA:
            return content
        try:
            wrapper = decode_json(content)
        except (ValueError, RecursionError) as error:
            raise PlanError("Invalid schema-mode plan JSON") from error
        if not isinstance(wrapper, dict) or set(wrapper) != {"plan"}:
            raise PlanError('Expected a single "plan" field in schema mode')
        return json.dumps(wrapper["plan"], ensure_ascii=False, separators=(",", ":"))

    def complete(
        self,
        instructions: str,
        user_content: str,
        schema: dict[str, object],
        remaining_seconds: float | None = None,
        *,
        stream_progress: Callable[[str], None] | None = None,
    ) -> str:
        """Send a message pair without running an agent or executing tools."""
        model = self.settings.model
        mode = model.structured_output
        payload: dict[str, object] = {
            "model": model.id,
            "messages": [
                {"role": "system", "content": instructions},
                {"role": "user", "content": user_content},
            ],
            "stream": stream_progress is not None,
            "temperature": model.temperature,
            "max_tokens": model.max_output_tokens,
        }
        native = model.backend == Backend.OLLAMA
        direct_groq = _direct_groq(model.base_url) and not native
        if model.reasoning_effort:
            supported = {
                "openai/gpt-oss-20b": {"low", "medium", "high"},
                "openai/gpt-oss-120b": {"low", "medium", "high"},
                "qwen/qwen3.8-27b": {"none", "default", "low", "medium", "high"},
            }
            if not direct_groq or model.reasoning_effort not in supported.get(
                model.id, set()
            ):
                raise ProviderError(
                    "Unsupported reasoning_effort for this endpoint/model"
                )
            if self.settings.profile == "gateway":
                raise ProviderError("The gateway does not accept reasoning_effort")
            payload["reasoning_effort"] = model.reasoning_effort
        if direct_groq and mode == StructuredOutput.JSON_SCHEMA and stream_progress:
            raise ProviderError("Groq schema mode requires non-streaming inference")
        if model.send_seed:
            payload["seed"] = model.seed
        if model.backend == Backend.LOCAL_LLAMA:
            payload["chat_template_kwargs"] = {"enable_thinking": model.thinking}
        if mode == StructuredOutput.JSON_SCHEMA:
            payload["response_format"] = {
                "type": mode,
                "json_schema": {
                    "name": "alea_plan",
                    "strict": True,
                    "schema": schema,
                },
            }
        elif mode == StructuredOutput.JSON_OBJECT:
            payload["response_format"] = {"type": mode}
        resource = "/chat/completions"
        if native:
            if stream_progress is not None:
                raise ProviderError("Ollama native requests use non-streaming JSON")
            resource = "/api/chat"
            options: dict[str, object] = {
                "num_ctx": model.context_window,
                "num_predict": model.max_output_tokens,
                "num_thread": model.threads,
                "temperature": model.temperature,
            }
            if model.send_seed:
                options["seed"] = model.seed
            payload = {
                "model": model.id,
                "messages": payload["messages"],
                "stream": False,
                "think": model.thinking,
                "options": options,
            }
            if mode != StructuredOutput.TEXT:
                payload["format"] = (
                    schema if mode == StructuredOutput.JSON_SCHEMA else "json"
                )
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode(
            "utf-8"
        )
        if len(body) > model.max_prompt_bytes:
            raise MathLimitError("Inference request exceeds model.max_prompt_bytes")
        timeout = float(model.request_timeout_seconds)
        if remaining_seconds is not None:
            timeout = min(timeout, remaining_seconds)
        started = monotonic()
        deadline = started + timeout
        attempts = 0
        retry_wait = 0.0
        failure = None
        envelope: dict[str, object] = {}
        try:
            while True:
                attempts += 1
                try:
                    remaining = deadline - monotonic()
                    raw = (
                        self._request("POST", resource, remaining, body)
                        if stream_progress is None
                        else self._request(
                            "POST",
                            resource,
                            remaining,
                            body,
                            stream_progress=stream_progress,
                        )
                    )
                    envelope = self._decode(raw)
                    if native:
                        envelope = _ollama_envelope(envelope)
                    break
                except RateLimited as error:
                    wait = (
                        None if error.delay is None else error.delay + uniform(0, 0.25)
                    )
                    if (
                        error.exhausted
                        or attempts > model.rate_limit_retries
                        or wait is None
                        or wait > model.max_retry_after_seconds
                        or wait >= deadline - monotonic()
                    ):
                        raise
                    waiting = monotonic()
                    try:
                        sleep(wait)
                    finally:
                        retry_wait += monotonic() - waiting
            return self._content(envelope)
        except ProviderError as error:
            if error.diagnostic is not None:
                error.diagnostic.update(
                    prompt_bytes=len(body),
                    max_output_tokens=model.max_output_tokens,
                    structured_output=str(mode),
                    stream=stream_progress is not None,
                )
            failure = (
                "authentication"
                if isinstance(error, AuthenticationError)
                else "rate_limit"
                if isinstance(error, RateLimited)
                else str(error.diagnostic["category"])
                if error.diagnostic
                else "provider"
            )
            raise
        except GenerationError as error:
            failure = "generation"
            error.diagnostic.update(
                prompt_bytes=len(body),
                max_output_tokens=model.max_output_tokens,
                structured_output=str(mode),
                stream=stream_progress is not None,
            )
            raise
        finally:
            usage = envelope.get("usage")
            prompt, completion = (
                (usage.get("prompt_tokens"), usage.get("completion_tokens"))
                if isinstance(usage, dict) and attempts == 1
                else (None, None)
            )
            details = (
                usage.get("completion_tokens_details")
                if isinstance(usage, dict)
                else None
            )
            reasoning = (
                details.get("reasoning_tokens") if isinstance(details, dict) else None
            )
            speed = envelope.get("generation_tokens_per_second")
            served = envelope.get("model")
            choices = envelope.get("choices")
            self.calls.append(
                InferenceCall(
                    monotonic() - started - retry_wait,
                    prompt if type(prompt) is int and prompt >= 0 else None,
                    completion if type(completion) is int and completion >= 0 else None,
                    served if isinstance(served, str) else None,
                    attempts,
                    retry_wait,
                    failure,
                    len(body),
                    reasoning
                    if type(reasoning) is int and reasoning >= 0 and attempts == 1
                    else None,
                    speed if isinstance(speed, float) else None,
                    truncated=bool(
                        failure == "generation"
                        and isinstance(choices, list)
                        and any(
                            isinstance(choice, dict)
                            and choice.get("finish_reason") == "length"
                            for choice in choices
                        )
                    ),
                )
            )

    def list_models(self) -> tuple[str, ...]:
        if self.settings.model.backend == Backend.OLLAMA:
            return tuple(self.ollama_models())
        response = self._decode(
            self._request("GET", "/models", self.settings.model.request_timeout_seconds)
        )
        models = response.get("data")
        if not isinstance(models, list):
            raise ProviderError("Invalid model-list response")
        return tuple(
            item["id"]
            for item in models
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        )

    def ollama_models(self, *, timeout: float | None = None) -> dict[str, str]:
        packet = self._decode(
            self._request(
                "GET",
                "/api/tags",
                self.settings.model.request_timeout_seconds
                if timeout is None
                else timeout,
            )
        )
        models = packet.get("models")
        if not isinstance(models, list):
            raise ProviderError("Invalid Ollama model-list response")
        return {
            row["name"]: row["digest"]
            for row in models
            if isinstance(row, dict)
            and isinstance(row.get("name"), str)
            and isinstance(row.get("digest"), str)
            and not row.get("remote_model")
            and not row.get("remote_host")
        }

    def _decode(self, body: bytes) -> dict[str, object]:
        try:
            packet = decode_json(body.decode("utf-8"))
        except (ValueError, RecursionError) as error:
            raise ProviderError("Invalid inference response envelope") from error
        if not isinstance(packet, dict):
            raise ProviderError("Invalid inference response envelope")
        return packet

    def _request(
        self,
        method: str,
        resource: str,
        timeout: float,
        body: bytes | None = None,
        *,
        stream_progress: Callable[[str], None] | None = None,
    ) -> bytes:
        model = self.settings.model
        if timeout <= 0:
            raise ProviderError("Inference request timed out")
        try:
            url = urlsplit(model.base_url)
            host, port = url.hostname, url.port
        except ValueError as error:
            raise ProviderError("Invalid inference endpoint") from error
        if self.settings.profile == "gateway" and not model.base_url:
            raise ProviderError(GATEWAY_UNCONFIGURED)
        if not model.id.strip() or not host or url.scheme not in {"http", "https"}:
            raise ProviderError("Configure model.id and model.base_url")
        if url.username is not None or url.query or url.fragment:
            raise ProviderError(
                "Inference URL must omit credentials, query and fragment"
            )
        loopback = host in LOOPBACK
        if model.backend == Backend.OLLAMA and (
            "/" in model.id or model.id.lower().endswith((":cloud", "-cloud"))
        ):
            raise ProviderError("Select an installed local Ollama model tag")
        if model.backend in {Backend.LOCAL_LLAMA, Backend.OLLAMA} and not loopback:
            raise ProviderError("The local provider requires a loopback endpoint")
        if model.backend == Backend.OPENAI_COMPATIBLE:
            if not self.settings.remote.allow_network:
                raise ProviderError("Set remote.allow_network for the remote provider")
            if model.billable and not self.settings.remote.allow_paid_requests:
                raise ProviderError(
                    "Billable inference requires remote.allow_paid_requests"
                )
        if not loopback and url.scheme != "https":
            raise ProviderError("Use HTTPS or an authorized loopback tunnel")
        token = (
            os.environ.get(model.api_key_env, "")
            if model.api_key_env
            and self.settings.profile != "gateway"
            and model.backend != Backend.OLLAMA
            else ""
        )
        if (
            model.api_key_env not in os.environ
            and self.settings.profile == "groq"
            and model.api_key_env == "GROQ_API_KEY"
            and model.base_url.rstrip("/") == "https://api.groq.com/openai/v1"
        ):
            try:
                token = read_token()
            except (OSError, ValueError) as error:
                message = "Cannot use saved Groq credential. Run make configure."
                raise AuthenticationError(
                    message,
                    diagnostic={
                        "category": "authentication",
                        "code": "invalid_saved_credential",
                        "type": None,
                        "http_status": None,
                        "message": message,
                    },
                ) from error
        if host == "api.groq.com" and not token:
            message = (
                "Use the direct Groq profile for api.groq.com."
                if self.settings.profile == "gateway"
                else f"Set {model.api_key_env} in the environment"
            )
            raise AuthenticationError(
                message,
                diagnostic={
                    "category": "authentication",
                    "code": "missing_credential",
                    "type": None,
                    "http_status": None,
                    "message": message,
                },
            )
        if token and not valid_token(token):
            message = "Invalid inference API key format"
            raise AuthenticationError(
                message,
                diagnostic={
                    "category": "authentication",
                    "code": "invalid_credential_format",
                    "type": None,
                    "http_status": None,
                    "message": message,
                },
            )
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream" if stream_progress else "application/json",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        connection_type = (
            http.client.HTTPSConnection
            if url.scheme == "https"
            else http.client.HTTPConnection
        )
        deadline = monotonic() + timeout
        connection = connection_type(host, port, timeout=timeout)
        try:
            path = url.path.rstrip("/")
            suffix = "/chat/completions"
            connection.request(
                method, path.removesuffix(suffix) + resource, body=body, headers=headers
            )
            with connection.getresponse() as response:
                status = response.status
                if status != 200:
                    diagnostic = _rejection(response)
                    if status == 404 and model.backend == Backend.OLLAMA:
                        raise ProviderError(
                            "Ollama model unavailable. Check ollama list and model.id.",
                            diagnostic=diagnostic,
                        )
                    if status == 429:
                        raise RateLimited(response.getheader("Retry-After"), diagnostic)
                    if status in (401, 403):
                        raise AuthenticationError(
                            f"Inference authentication failed (HTTP {status}). "
                            + (
                                f"Check {model.api_key_env} and its endpoint access."
                                if model.api_key_env
                                else "Check public gateway access."
                            ),
                            diagnostic=diagnostic,
                        )
                    if diagnostic["category"] == "generation":
                        raise GenerationError(
                            "Return shorter JSON with only the requested plan fields.",
                            diagnostic,
                        )
                    message = str(diagnostic["message"])
                    if (
                        status in (400, 422)
                        and model.structured_output != StructuredOutput.TEXT
                    ):
                        message += (
                            " Check model parameters and structured-output support."
                        )
                        diagnostic["message"] = message
                    raise ProviderError(message, diagnostic=diagnostic)
                if stream_progress is not None:
                    content_type = response.getheader("Content-Type") or ""
                    if (
                        content_type.split(";", 1)[0].strip().lower()
                        != "text/event-stream"
                    ):
                        raise ProviderError(
                            "Configured endpoint did not return an SSE stream"
                        )
                    return self._stream(response, deadline, stream_progress)
                data = bytearray()
                while True:
                    if monotonic() >= deadline:
                        raise TimeoutError
                    chunk = response.read1(
                        min(8192, model.max_http_response_bytes + 1 - len(data))
                    )
                    if not chunk:
                        return bytes(data)
                    data.extend(chunk)
                    if len(data) > model.max_http_response_bytes:
                        raise MathLimitError(
                            "Inference HTTP response exceeds size limit"
                        )
        except ProviderError:
            raise
        except TimeoutError as error:
            raise ProviderError(
                "Inference request timed out", diagnostic={"category": "timeout"}
            ) from error
        except (OSError, http.client.HTTPException) as error:
            message = (
                "Ollama unavailable. Start ollama serve on loopback."
                if model.backend == Backend.OLLAMA
                else "Inference connection failed"
            )
            raise ProviderError(
                message, diagnostic={"category": "connection"}
            ) from error
        finally:
            connection.close()

    def _stream(
        self,
        response: http.client.HTTPResponse,
        deadline: float,
        progress: Callable[[str], None],
    ) -> bytes:
        """Collect bounded SSE deltas for normal validation without exposing them."""
        content: list[str] = []
        frame: list[bytes] = []
        message: dict[str, object] = {}
        metadata: dict[str, object] = {}
        finish = None
        notified = -float("inf")
        remaining = self.settings.model.max_http_response_bytes
        while True:
            if monotonic() >= deadline:
                raise TimeoutError
            line = response.readline(remaining + 1)
            remaining -= len(line)
            if remaining < 0:
                raise MathLimitError("Inference HTTP response exceeds size limit")
            if not line:
                raise ProviderError("Inference stream ended before its terminator")
            line = line.rstrip(b"\r\n")
            if line.startswith(b"data:"):
                frame.append(line[5:].removeprefix(b" "))
                continue
            if line or not frame:
                continue
            data = b"\n".join(frame)
            frame.clear()
            if data == b"[DONE]":
                if finish is None:
                    raise ProviderError(
                        "Inference stream ended without a finish reason"
                    )
                message["content"] = "".join(content)
                return json.dumps(
                    {
                        **metadata,
                        "choices": [{"message": message, "finish_reason": finish}],
                    }
                ).encode()
            chunk = self._decode(data)
            for key in ("model", "usage"):
                if chunk.get(key) is not None:
                    metadata[key] = chunk[key]
            choices = chunk.get("choices")
            if choices == []:
                continue
            if not isinstance(choices, list) or len(choices) != 1:
                raise ProviderError("Invalid inference stream choice")
            choice = choices[0]
            if not isinstance(choice, dict) or not isinstance(
                delta := choice.get("delta"), dict
            ):
                raise ProviderError("Invalid inference stream delta")
            if choice.get("finish_reason") is not None:
                finish = choice["finish_reason"]
            for key in ("refusal", "tool_calls"):
                if delta.get(key):
                    message[key] = True
            text = delta.get("content")
            if isinstance(text, str) and text:
                content.append(text)
                now = monotonic()
                if now - notified >= 0.5:
                    progress("receiving")
                    notified = now

    def _content(self, packet: dict[str, object]) -> str:
        choices = packet.get("choices")
        if not isinstance(choices, list) or len(choices) != 1:
            raise ProviderError("Inference response must contain one choice")
        choice = choices[0]
        if not isinstance(choice, dict):
            raise ProviderError("Invalid inference choice")
        finish = choice.get("finish_reason")
        if finish == "length":
            feedback = "Model output truncated. Return a shorter plan."
            raise GenerationError(
                feedback,
                {
                    "category": "generation",
                    "code": "output_truncated",
                    "type": None,
                    "http_status": 200,
                    "message": feedback,
                },
            )
        message = choice.get("message")
        if not isinstance(message, dict):
            raise ProviderError("Missing inference message")
        if message.get("refusal") or finish == "content_filter":
            return json.dumps(
                {
                    "status": "unsupported",
                    "message": (
                        "Le modèle a refusé la demande."
                        if self.settings.app.language == "fr"
                        else "The model declined the request."
                    ),
                }
            )
        content = message.get("content")
        if finish not in ("stop", None) or message.get("tool_calls"):
            raise PlanError("Return plan JSON as message content")
        if not isinstance(content, str) or not content.strip():
            raise PlanError("Missing plan JSON")
        if len(content) > self.settings.agent.max_response_chars:
            raise MathLimitError("Provider response size limit exceeded")
        return content
