"""Serve ALEA's graphical interface on the local loopback address."""

import argparse
import base64
import json
import re
from collections.abc import Callable, Mapping
from contextlib import nullcontext
from dataclasses import replace
from fractions import Fraction
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol, cast
from uuid import uuid4

from alea.agent.explain import answer_summary, explanation
from alea.agent.plans import decode_json
from alea.agent.provider import DEMO_FOLLOWUPS, DEMO_QUESTIONS
from alea.agent.render import render
from alea.config import load_settings
from alea.conversation import read_history
from alea.lab import Job, Lab, verification
from alea.local_runtime import local_ollama
from alea.reasoning.artifact import digest_field, object_fields, observe_configured
from alea.reasoning.plots import beta_density, loss_endpoints, reliability_points
from alea.reasoning.probability import Beta
from alea.reasoning.reliability import (
    DEFAULT_LOSS_POLICY,
    DEFAULT_PRIOR,
    Estimate,
    LossPolicy,
    compare_losses,
)
from alea.registry import TOOL_REGISTRY, ToolRegistry
from alea.retrieval.corpus import load_corpus
from alea.settings import Backend, Language, Settings
from alea.solution import Approximation, Distribution, Finite, Table, magnitude
from alea.solution_adapter import exercise_from_answer
from alea.tutor import tutor_reply, wants_graph
from alea.visualization import export

MAX_BODY = 64_000
ASSETS = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/lab.js": ("lab.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/retrieval.json": ("retrieval.json", "application/json"),
    "/math.js": ("math.js", "text/javascript"),
    "/vendor/katex/katex.min.js": ("vendor/katex/katex.min.js", "text/javascript"),
    "/vendor/katex/katex.min.css": ("vendor/katex/katex.min.css", "text/css"),
}


class CampaignPlan(Protocol):
    def preview(self) -> dict[str, object]: ...
    def job(self, identifier: str, *, resume: bool) -> Job: ...


CampaignPlanner = Callable[[Mapping[str, object], Mapping[str, Settings]], CampaignPlan]


def illustrative_decision(
    successes: int = 8,
    failures: int = 2,
    prior: Beta = DEFAULT_PRIOR,
    losses: LossPolicy = DEFAULT_LOSS_POLICY,
) -> dict[str, object]:
    estimate = Estimate(successes, successes + failures, prior)
    decision = compare_losses(
        estimate.posterior.mean,
        correct=losses.correct,
        incorrect=losses.incorrect,
        abstain=losses.abstain,
    )
    return {
        "successes": estimate.successes,
        "failures": estimate.observations - estimate.successes,
        "prior": [estimate.prior.alpha, estimate.prior.beta],
        "posterior": [estimate.posterior.alpha, estimate.posterior.beta],
        "mean": str(estimate.posterior.mean),
        "posterior_variance": str(estimate.posterior.variance),
        "beta_points": [
            [x, beta_density(prior, x), beta_density(estimate.posterior, x)]
            for index in range(1, 100)
            for x in (index / 100,)
        ],
        "loss_endpoints": [
            [float(item) for item in endpoints] for endpoints in loss_endpoints(losses)
        ],
        "losses": [str(losses.correct), str(losses.incorrect), str(losses.abstain)],
        "answer_loss": str(decision.answer_loss),
        "abstain_loss": str(decision.abstain_loss),
        "recommendation": decision.recommended,
    }


def illustration_request(value: object) -> dict[str, object]:
    fields = object_fields(value)

    def count(key: str, minimum: int) -> int:
        raw = fields.get(key)
        if type(raw) is not int or not minimum <= raw <= 100:
            raise ValueError("Enter integer counts in the displayed range.")
        return raw

    def loss(key: str) -> Fraction:
        raw = fields.get(key)
        if not isinstance(raw, str) or not re.fullmatch(
            r"[0-9]{1,8}(?:[./][0-9]{1,8})?", raw
        ):
            raise ValueError("Enter a decimal or fraction loss from 0 to 100.")
        try:
            value = Fraction(raw)
        except (ValueError, ZeroDivisionError):
            raise ValueError(
                "Enter a decimal or fraction loss from 0 to 100."
            ) from None
        if not 0 <= value <= 100:
            raise ValueError("Enter a decimal or fraction loss from 0 to 100.")
        return value

    return illustrative_decision(
        count("successes", 0),
        count("failures", 0),
        Beta(count("alpha", 1), count("beta", 1)),
        LossPolicy(loss("correct"), loss("incorrect"), loss("abstain")),
    )


def calibration_summary(path: Path) -> dict[str, object]:
    points = reliability_points(path)
    report = object_fields(decode_json(path.read_text(encoding="utf-8")))
    return {
        key: report.get(key)
        for key in (
            "development_fingerprint",
            "reviews",
            "scored",
            "brier",
            "base_rate_brier",
            "replay_mean_loss",
            "always_answer_mean_loss",
            "policy_abstentions",
            "tested_strata",
        )
    } | {
        "points": [[float(x), float(y), n] for x, y, n in points],
    }


def reviewed_summary(path: Path) -> dict[str, object]:
    report = object_fields(decode_json(path.read_text(encoding="utf-8")))
    if report.get("schema") != "alea-reviewed-reference-1":
        raise ValueError("Expected a reviewed reference report")
    digest = digest_field(report.get("results_sha256"))
    digest_field(report.get("annotations_sha256"))
    fields = (
        "well_posed_trials",
        "overall_correctness",
        "coverage",
        "selective_accuracy",
        "median_inference_seconds",
        "prompt_tokens",
        "completion_tokens",
        "backend_failures",
        "bernoulli",
        "family_success",
        "correctness_given_correct_modeling",
        "by_chapter",
        "tool_selection_correct",
        "cumulative_correctness",
        "scored_correct_answers",
        "scored_incorrect_answers",
        "trial_statuses",
        "p95_inference_seconds",
        "solved_after_correction",
        "corrected_trials",
        "parameters_correct",
    )
    return {
        "results_sha256": digest,
        "split": report["split"],
        "model": report["model"],
        "dataset": report.get("dataset"),
        "selection": report.get("selection"),
        "seed": report.get("seed"),
        "paired": report.get("paired_family_contrasts"),
        "modes": {
            mode: {key: object_fields(stats).get(key) for key in fields}
            for mode, stats in object_fields(report["metrics"]).items()
        },
    }


class InvalidBrowserInput(ValueError):
    """Request validation error with a safe user-visible description."""

    def payload(self) -> dict[str, object]:
        return {"error": str(self), "layer": "browser_request", "code": "invalid_input"}


def solve_request(
    request: object,
    settings: Settings,
    *,
    profiles: Mapping[str, Settings] | None = None,
    progress: Callable[[str], None] | None = None,
) -> dict[str, object]:
    """Validate browser input and delegate to the shared checked solver."""
    required = {"question", "language", "knowledge", "tools", "graphs"}
    if not isinstance(request, dict) or (
        not required <= request.keys()
        or request.keys() - required - {"history", "profile", "options"}
    ):
        raise InvalidBrowserInput("Invalid exercise request fields.")
    available = profiles or {settings.profile: settings}
    profile = request.get("profile", settings.profile)
    if not isinstance(profile, str) or profile not in available:
        raise InvalidBrowserInput(
            "The selected profile is not configured on this server."
        )
    settings = available[profile]
    question = request["question"]
    if (
        not isinstance(question, str)
        or not question.strip()
        or len(question) > settings.app.max_question_chars
        or any(
            type(request[key]) is not bool for key in ("knowledge", "tools", "graphs")
        )
    ):
        raise InvalidBrowserInput("Check the question length and resource selections.")
    try:
        language = Language(request["language"])
    except (ValueError, TypeError) as error:
        raise InvalidBrowserInput("Choose French or English.") from error
    try:
        turns = read_history(request.get("history", []))
    except ValueError as error:
        raise InvalidBrowserInput(str(error)) from error
    options = request.get("options", {})
    if not isinstance(options, dict) or options.keys() - {
        "policy",
        "balanced",
        "corrections",
        "reasoning",
        "top_k",
        "max_candidate_tools",
        "context_token_budget",
    }:
        raise InvalidBrowserInput("The conversation contains unknown settings.")
    policy = options.get("policy", "verified")
    balanced = options.get("balanced", False)
    corrections = options.get("corrections", True)
    reasoning = options.get("reasoning", settings.reasoning.observe)
    if policy not in ("verified", "experimental") or any(
        type(value) is not bool for value in (balanced, corrections, reasoning)
    ):
        raise InvalidBrowserInput("Check verification and retrieval switches.")
    budget = {}
    for key, maximum in (
        ("top_k", 32),
        ("max_candidate_tools", 32),
        ("context_token_budget", 12000),
    ):
        if key in options:
            value = options[key]
            if type(value) is not int or not 1 <= value <= maximum:
                raise InvalidBrowserInput(
                    "A retrieval setting is outside the supported range."
                )
            budget[key] = value
    settings = replace(
        settings,
        app=replace(settings.app, language=language),
        rag=replace(
            settings.rag,
            top_k=budget.get("top_k", settings.rag.top_k),
            max_candidate_tools=budget.get(
                "max_candidate_tools", settings.rag.max_candidate_tools
            ),
            context_token_budget=budget.get(
                "context_token_budget", settings.rag.context_token_budget
            ),
        ),
        agent=replace(
            settings.agent, max_retries=settings.agent.max_retries if corrections else 0
        ),
        reasoning=replace(settings.reasoning, observe=reasoning),
    )
    registry = TOOL_REGISTRY if request["tools"] else ToolRegistry({})
    answer = tutor_reply(
        question,
        settings,
        turns,
        include_knowledge=request["knowledge"],
        registry=registry,
        balanced=balanced,
        policy=policy,
        progress=progress,
    )
    payload = cast(dict[str, object], json.loads(render(answer, structured=True)))
    if answer.provider == "tutor":
        payload["display"] = payload["message"]
        payload["context_summary"] = answer_summary(answer)
        payload["conversation"] = {
            "used_turns": answer.context_turns,
            "profile": profile,
        }
        return payload
    solution = answer.solution()
    payload["solution_json"] = solution.dumps()
    payload["display"] = explanation(answer, language)
    payload["context_summary"] = answer_summary(answer)
    if exercise := exercise_from_answer(answer, solution):
        payload["exercise_json"] = exercise.dumps()
    payload["result_text"] = str(answer.result) if answer.result is not None else None
    payload["step_values"] = [
        str(row.result) if row.result is not None else None for row in answer.trace
    ]
    if isinstance(solution.result, Distribution):
        points = solution.result.masses
        payload["result_table"] = {
            "columns": ["x", "P(X = x)"],
            "rows": [[_display_cell(p.x), _display_cell(p.y)] for p in points[:40]],
            "total": len(points),
        }
    elif isinstance(solution.result, Table):
        rows = solution.result.rows
        payload["result_table"] = {
            "columns": solution.result.columns,
            "rows": [[_display_cell(cell) for cell in row] for row in rows[:40]],
            "total": len(rows),
        }
    payload["conversation"] = {"used_turns": answer.context_turns, "profile": profile}
    observation = observe_configured(
        answer,
        settings,
        full_resources=(
            request["knowledge"]
            and request["tools"]
            and corrections
            and policy == "verified"
            and not balanced
            and not answer.context_turns
        ),
    )
    payload["reasoning"] = json.loads(observation.dumps())
    if (request["graphs"] or wants_graph(question)) and answer.provider != "tutor":
        try:
            settings.evaluation.output_dir.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(
                prefix=".alea-graph-", dir=settings.evaluation.output_dir
            ) as temporary:
                plots = export(solution, Path(temporary), ("png",), sample=True)
                payload["images"] = [
                    {
                        "kind": plot.kind,
                        "provenance": plot.provenance,
                        "base64": base64.b64encode(
                            Path(plot.path).read_bytes()
                        ).decode(),
                    }
                    for plot in plots
                ]
        except (OSError, ValueError, RuntimeError, OverflowError):
            payload["graph_unavailable"] = True
    return payload


def _display_cell(value: Finite | str) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, Approximation):
        return f"≈ {value.decimal}"
    return str(magnitude(value))


def handler_for(
    settings: Settings,
    port: int,
    *,
    reviewed: dict[str, object] | None = None,
    calibration: dict[str, object] | None = None,
    profiles: Mapping[str, Settings] | None = None,
    lab: Lab | None = None,
    prepare_campaign: CampaignPlanner | None = None,
) -> type[BaseHTTPRequestHandler]:
    origin = f"http://127.0.0.1:{port}"
    available = {settings.profile: settings, **(profiles or {})}

    class Handler(BaseHTTPRequestHandler):
        def setup(self) -> None:
            self.request.settimeout(10)
            super().setup()

        def log_message(self, format: str, *args: object) -> None:
            return

        def reply(self, status: HTTPStatus, body: bytes, media: str) -> None:
            self.begin(status, media, len(body))
            self.wfile.write(body)

        def begin(self, status: HTTPStatus, media: str, length: int | None) -> None:
            self.send_response(status)
            self.send_header("Content-Type", f"{media}; charset=utf-8")
            if length is not None:
                self.send_header("Content-Length", str(length))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; img-src 'self' data:; "
                "style-src 'self' 'unsafe-inline'; "
                "object-src 'none'; frame-ancestors 'none'; base-uri 'none'",
            )
            self.end_headers()

        def json(self, status: HTTPStatus, value: object) -> None:
            self.reply(
                status,
                json.dumps(value, ensure_ascii=False).encode(),
                "application/json",
            )

        def do_GET(self) -> None:
            if self.headers.get_all("Host") != [f"127.0.0.1:{port}"]:
                self.json(HTTPStatus.FORBIDDEN, {"error": "Invalid local host"})
                return
            if self.path == "/api/session":
                self.json(
                    HTTPStatus.OK,
                    {
                        "backend": settings.model.backend,
                        "language": settings.app.language,
                        "max_question_chars": settings.app.max_question_chars,
                        "illustration": illustrative_decision(),
                        "reviewed": reviewed,
                        "calibration": calibration,
                        "current_profile": settings.profile,
                        "followups": tuple(DEMO_FOLLOWUPS),
                        "profiles": {
                            name: {
                                "backend": item.model.backend,
                                "model": item.model.id,
                                "campaign": prepare_campaign is not None
                                and item.model.backend != Backend.MOCK
                                and not item.model.billable
                                and bool(item.model.base_url and item.model.id)
                                and (
                                    item.model.backend == Backend.LOCAL_LLAMA
                                    or item.remote.allow_network
                                ),
                                "max_question_chars": item.app.max_question_chars,
                                "corrections": item.agent.max_retries,
                                "reasoning": item.reasoning.observe,
                                "top_k": item.rag.top_k,
                                "max_candidate_tools": item.rag.max_candidate_tools,
                                "context_token_budget": item.rag.context_token_budget,
                            }
                            for name, item in available.items()
                        },
                        "demos": DEMO_QUESTIONS
                        if any(
                            item.model.backend == Backend.MOCK
                            for item in available.values()
                        )
                        else {},
                    },
                )
            elif self.path == "/api/lab" and lab is not None:
                self.json(HTTPStatus.OK, lab.snapshot())
            elif self.path == "/api/library":
                try:
                    _, concepts = load_corpus(settings.rag.course_path)
                except (OSError, ValueError):
                    self.json(
                        HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Course unavailable"}
                    )
                    return
                self.json(
                    HTTPStatus.OK,
                    {
                        "concepts": [
                            {"id": c.source_id, "title": c.title, "excerpt": c.excerpt}
                            for c in concepts
                        ],
                        "tools": [
                            {
                                "id": t.id,
                                "description": t.description,
                                "formula": t.formula,
                            }
                            for t in TOOL_REGISTRY.values()
                        ],
                    },
                )
            elif re.fullmatch(r"/vendor/katex/fonts/KaTeX_[\w-]+\.woff2", self.path):
                font = files("alea").joinpath("web_assets", self.path.removeprefix("/"))
                try:
                    data = font.read_bytes()
                except OSError:
                    self.json(HTTPStatus.NOT_FOUND, {"error": "Font unavailable"})
                    return
                self.reply(HTTPStatus.OK, data, "font/woff2")
            elif self.path in ASSETS:
                name, media = ASSETS[self.path]
                try:
                    body = files("alea").joinpath("web_assets", name).read_bytes()
                except OSError:
                    self.json(HTTPStatus.NOT_FOUND, {"error": "Asset unavailable"})
                    return
                self.reply(HTTPStatus.OK, body, media)
            else:
                self.json(HTTPStatus.NOT_FOUND, {"error": "Unknown route"})

        def do_POST(self) -> None:
            if self.headers.get_all("Host") != [
                f"127.0.0.1:{port}"
            ] or self.headers.get_all("Origin") != [origin]:
                self.json(HTTPStatus.FORBIDDEN, {"error": "Invalid local origin"})
                return
            experiment_routes = {"/api/lab", "/api/lab/preview"}
            routes = {"/api/solve", "/api/conversation", "/api/illustration"}
            if lab is not None:
                routes.update(experiment_routes)
            if self.path not in routes:
                self.json(HTTPStatus.NOT_FOUND, {"error": "Unknown route"})
                return
            try:
                lengths = self.headers.get_all("Content-Length") or []
                if (
                    len(lengths) != 1
                    or self.headers.get("Transfer-Encoding") is not None
                    or self.headers.get_content_type() != "application/json"
                    or not 0 < (length := int(lengths[0])) <= MAX_BODY
                ):
                    raise ValueError("Invalid request framing")
                raw = self.rfile.read(length)
                if len(raw) != length:
                    raise ValueError("Truncated request")
                request = decode_json(raw.decode())
            except (ValueError, TypeError, RecursionError):
                self.json(
                    HTTPStatus.BAD_REQUEST,
                    {
                        "error": "Invalid JSON or request framing.",
                        "layer": "browser_request",
                        "code": "invalid_framing",
                    },
                )
                return
            try:
                if self.path == "/api/conversation":
                    self.conversation(request)
                    return
                if lab is not None and self.path in experiment_routes:
                    self.lab_request(request, lab)
                    return
                if self.path == "/api/illustration":
                    try:
                        self.json(HTTPStatus.OK, illustration_request(request))
                    except (ValueError, TypeError) as error:
                        self.json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                    return
                payload = solve_request(request, settings, profiles=available)
            except InvalidBrowserInput as error:
                self.json(HTTPStatus.BAD_REQUEST, error.payload())
                return
            except (ValueError, TypeError, RecursionError):
                self.json(
                    HTTPStatus.INTERNAL_SERVER_ERROR,
                    {
                        "error": "The local solver could not prepare its response.",
                        "layer": "solver",
                        "code": "response_error",
                    },
                )
                return
            self.json(HTTPStatus.OK, payload)

        def lab_request(self, request: object, laboratory: Lab) -> None:
            try:
                fields = object_fields(request)
                action = fields.get("action")
                if self.path == "/api/lab/preview" or action == "campaign":
                    if prepare_campaign is None:
                        raise ValueError(
                            "Start the workspace with make web for campaigns."
                        )
                    campaign = prepare_campaign(fields, available)
                    if self.path == "/api/lab/preview":
                        self.json(HTTPStatus.OK, campaign.preview())
                        return
                    if fields.get("authorized") is not True:
                        raise ValueError(
                            "Confirm the preview before starting inference."
                        )
                    resume_id = fields.get("resume", "")
                    if not isinstance(resume_id, str):
                        raise ValueError("Invalid campaign identifier.")
                    identifier = resume_id or uuid4().hex
                    laboratory.start(
                        "campaign", campaign.job(identifier, resume=bool(resume_id))
                    )
                elif action == "verification" and isinstance(
                    group := fields.get("group"), str
                ):
                    laboratory.start("verification", verification(group))
                elif action == "cancel":
                    laboratory.cancel()
                else:
                    raise ValueError("Choose a laboratory action.")
            except (ValueError, OSError) as error:
                self.json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                return
            self.json(HTTPStatus.ACCEPTED, laboratory.snapshot())

        def conversation(self, request: object) -> None:
            self.begin(HTTPStatus.OK, "application/x-ndjson", None)

            def emit(event: dict[str, object]) -> None:
                self.wfile.write(
                    (json.dumps(event, ensure_ascii=False) + "\n").encode()
                )
                self.wfile.flush()

            try:
                try:
                    answer = solve_request(
                        request,
                        settings,
                        profiles=available,
                        progress=lambda phase: emit({"phase": phase}),
                    )
                    emit({"answer": answer})
                except InvalidBrowserInput as error:
                    emit(error.payload())
                except (ValueError, TypeError, RecursionError):
                    emit(
                        {
                            "error": "The local solver could not prepare its response.",
                            "layer": "solver",
                            "code": "response_error",
                        }
                    )
            except (BrokenPipeError, ConnectionResetError):
                return

    return Handler


def main(
    *,
    prepare_campaign: CampaignPlanner | None = None,
    default_profile: str | None = None,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--profile")
    parser.add_argument("--allow-profile", action="append", default=[])
    parser.add_argument("--local", action="store_true", help="Serve only local Ollama")
    parser.add_argument(
        "--provision-local", action="store_true", help=argparse.SUPPRESS
    )
    parser.add_argument("--check", action="store_true", help="Check the local model")
    parser.add_argument("--reviewed-report", type=Path)
    parser.add_argument("--calibration-report", type=Path)
    parser.add_argument("--set", action="append", nargs=2, default=[])
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 through 65535")
    if args.local and (args.profile not in (None, "ollama") or args.allow_profile):
        parser.error("Local launch only supports the Ollama profile.")
    if (args.check or args.provision_local) and not args.local:
        parser.error("Local setup requires --local.")
    laboratory = Lab()
    try:
        settings = load_settings(
            args.config,
            profile="ollama" if args.local else args.profile,
            default_profile=default_profile,
            overrides=dict(args.set),
        )
        reviewed = (
            reviewed_summary(args.reviewed_report) if args.reviewed_report else None
        )
        calibration = (
            calibration_summary(args.calibration_report)
            if args.calibration_report
            else None
        )
        profiles = {
            name: load_settings(args.config, profile=name, overrides=dict(args.set))
            for name in args.allow_profile
            if name != settings.profile
        }
        runtime = (
            local_ollama(settings, provision=args.provision_local)
            if args.local
            else nullcontext(settings)
        )
        with runtime as active:
            if args.local:
                print(
                    f"Ollama · {active.model.id} · {active.model.base_url}", flush=True
                )
            if args.check:
                return 0
            with ThreadingHTTPServer(
                ("127.0.0.1", args.port),
                handler_for(
                    active,
                    args.port,
                    reviewed=reviewed,
                    calibration=calibration,
                    profiles=profiles,
                    lab=laboratory,
                    prepare_campaign=prepare_campaign,
                ),
            ) as server:
                print(f"ALEA · http://127.0.0.1:{args.port}", flush=True)
                server.serve_forever()
    except KeyboardInterrupt:
        laboratory.close()
        return 0
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
