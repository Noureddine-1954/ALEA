"""Non-streaming local and remote Chat Completions adapters."""

import http.client
import json
import os
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit

from alea.agent.plans import PlanError, decode_json
from alea.agent.provider import ProviderError, Request
from alea.agent.schema import plan_schema
from alea.mathematics.validation import MathLimitError
from alea.retrieval import evidence
from alea.settings import Backend, Settings, StructuredOutput

LOOPBACK = {"127.0.0.1", "::1", "localhost"}


class AuthenticationError(ProviderError):
    """A missing, malformed, or rejected credential."""


class RateLimited(ProviderError):
    def __init__(self, retry_after: str | None) -> None:
        super().__init__("Inference request failed (HTTP 429)")
        self.delay = (
            int(retry_after)
            if isinstance(retry_after, str)
            and len(retry_after) <= 4
            and retry_after.isascii()
            and retry_after.isdecimal()
            else None
        )


@dataclass(frozen=True)
class InferenceCall:
    seconds: float
    prompt_tokens: int | None
    completion_tokens: int | None
    served_model: str | None
    transport_attempts: int = 1
    retry_wait_seconds: float = 0.0
    operational_failure: str | None = None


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
                else files("alea").joinpath("prompts", "plan.txt")
            )
            with path.open("rb") as stream:
                instructions = stream.read(model.max_prompt_bytes + 1).decode("utf-8")
        except (OSError, UnicodeError) as error:
            raise ProviderError("Cannot read UTF-8 plan prompt") from error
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
                    applicability=c.applicability,
                    formula=request.registry[c.id].formula,
                )
                for c in request.context.tools
            ],
            "notes": evidence(request.context) if self.include_notes else [],
        }
        if request.feedback:
            context["correction"] = {
                "feedback": request.feedback[:500],
                "previous_response": request.previous_response[:1500],
            }
        if mode == StructuredOutput.JSON_SCHEMA:
            instructions += '\nWrap the plan in an object with a single "plan" field.'
        content = self.complete(
            instructions,
            json.dumps(context, ensure_ascii=False, separators=(",", ":")),
            plan_schema(request.context, request.registry)
            if mode == StructuredOutput.JSON_SCHEMA
            else {},
            request.remaining_seconds,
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
            "stream": False,
            "temperature": model.temperature,
            "max_tokens": model.max_output_tokens,
        }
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
                    envelope = self._decode(
                        self._request(
                            "POST", "/chat/completions", deadline - monotonic(), body
                        )
                    )
                    break
                except RateLimited as error:
                    wait = error.delay
                    if (
                        attempts > model.rate_limit_retries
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
            failure = (
                "authentication"
                if isinstance(error, AuthenticationError)
                else "rate_limit"
                if isinstance(error, RateLimited)
                else "provider"
            )
            raise
        finally:
            usage = envelope.get("usage")
            prompt, completion = (
                (usage.get("prompt_tokens"), usage.get("completion_tokens"))
                if isinstance(usage, dict)
                else (None, None)
            )
            served = envelope.get("model")
            self.calls.append(
                InferenceCall(
                    monotonic() - started - retry_wait,
                    prompt if type(prompt) is int and prompt >= 0 else None,
                    completion if type(completion) is int and completion >= 0 else None,
                    served if isinstance(served, str) else None,
                    attempts,
                    retry_wait,
                    failure,
                )
            )

    def list_models(self) -> tuple[str, ...]:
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

    def _decode(self, body: bytes) -> dict[str, object]:
        try:
            packet = decode_json(body.decode("utf-8"))
        except (ValueError, RecursionError) as error:
            raise ProviderError("Invalid inference response envelope") from error
        if not isinstance(packet, dict):
            raise ProviderError("Invalid inference response envelope")
        return packet

    def _request(
        self, method: str, resource: str, timeout: float, body: bytes | None = None
    ) -> bytes:
        model = self.settings.model
        if timeout <= 0:
            raise ProviderError("Inference request timed out")
        try:
            url = urlsplit(model.base_url)
            host, port = url.hostname, url.port
        except ValueError as error:
            raise ProviderError("Invalid inference endpoint") from error
        if not model.id.strip() or not host or url.scheme not in {"http", "https"}:
            raise ProviderError("Configure model.id and model.base_url")
        if url.username is not None or url.query or url.fragment:
            raise ProviderError(
                "Inference URL must omit credentials, query and fragment"
            )
        loopback = host in LOOPBACK
        if model.backend == Backend.LOCAL_LLAMA and not loopback:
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
        token = os.environ.get(model.api_key_env, "")
        if host == "api.groq.com" and not token:
            raise AuthenticationError(f"Set {model.api_key_env} in the environment")
        if token and (
            not token.isascii() or any(not 33 <= ord(c) <= 126 for c in token)
        ):
            raise AuthenticationError("Invalid inference API key format")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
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
                if status == 429:
                    raise RateLimited(response.getheader("Retry-After"))
                if status in (401, 403):
                    raise AuthenticationError(
                        f"Inference authentication failed (HTTP {status}). "
                        f"Check {model.api_key_env} and its endpoint access."
                    )
                if (
                    resource == "/chat/completions"
                    and status in (400, 422)
                    and model.structured_output != StructuredOutput.TEXT
                ):
                    raise ProviderError(
                        f"Inference rejected the request (HTTP {status}). "
                        "Check model parameters and structured-output support."
                    )
                if status != 200:
                    raise ProviderError(f"Inference request failed (HTTP {status})")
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
            raise ProviderError("Inference request timed out") from error
        except (OSError, http.client.HTTPException) as error:
            raise ProviderError("Inference connection failed") from error
        finally:
            connection.close()

    def _content(self, packet: dict[str, object]) -> str:
        choices = packet.get("choices")
        if not isinstance(choices, list) or len(choices) != 1:
            raise ProviderError("Inference response must contain one choice")
        choice = choices[0]
        if not isinstance(choice, dict):
            raise ProviderError("Invalid inference choice")
        finish = choice.get("finish_reason")
        if finish == "length":
            raise PlanError("Model output truncated. Return a shorter plan.")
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
