"""Command-line interface for ALEA."""

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path

from alea.agent import solve
from alea.agent.provider import DEMO_QUESTIONS
from alea.agent.render import render
from alea.config import ConfigError, load_settings
from alea.diagnostics import diagnose
from alea.reasoning.artifact import observe_configured
from alea.registry import TOOL_REGISTRY
from alea.retrieval import coverage, retrieve
from alea.retrieval.corpus import load_corpus
from alea.settings import Language, OutputFormat, Settings
from alea.solution import Solution
from alea.terminal import banner, prompt
from alea.terminal_session import run_terminal
from alea.visualization import Format, export, read_solution


def _graphs(
    solution: Solution,
    directory: Path,
    formats: tuple[Format, ...],
    *,
    sample: bool,
    observations: bool = False,
) -> dict[str, object]:
    try:
        artifacts = export(
            solution, directory, formats, sample=sample, observations=observations
        )
    except (ValueError, OSError, OverflowError, RuntimeError) as error:
        return {"artifacts": [], "status": "error", "message": str(error)}
    return {
        "artifacts": [asdict(artifact) for artifact in artifacts],
        "status": "rendered" if artifacts else "no_graphs",
    }


def _print_graphs(result: dict[str, object]) -> None:
    artifacts = result["artifacts"]
    if isinstance(artifacts, list) and artifacts:
        for item in artifacts:
            print(f"{item['path']} [{item['provenance']}]")
    elif result["status"] == "error":
        print(result["message"], file=sys.stderr)
    else:
        print("No renderable graph data.", file=sys.stderr)


def _solve(
    question: str,
    settings: Settings,
    *,
    trace: bool,
    no_rag: bool = False,
    no_tools: bool = False,
    excluded_tools: tuple[str, ...] = (),
    excluded_sources: tuple[str, ...] = (),
    policy: str = "verified",
    graph_directory: Path | None = None,
    graph_formats: tuple[Format, ...] = ("png",),
    sample_graphs: bool = False,
) -> int:
    registry = TOOL_REGISTRY.excluding(excluded_tools)
    if no_tools:
        registry = TOOL_REGISTRY.excluding(tuple(TOOL_REGISTRY))
    answer = solve(
        question,
        settings,
        registry=registry,
        include_knowledge=not no_rag,
        excluded_sources=excluded_sources,
        policy=policy,
    )
    structured = settings.app.output_format == OutputFormat.JSON
    output = render(
        answer, structured=structured, language=settings.app.language, trace=trace
    )
    if settings.reasoning.observe:
        record = observe_configured(
            answer,
            settings,
            full_resources=not (
                no_rag
                or no_tools
                or excluded_tools
                or excluded_sources
                or policy != "verified"
            ),
        )
        if structured:
            payload = json.loads(output)
            payload["reasoning"] = json.loads(record.dumps())
            output = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        elif record.estimate is None:
            output += (
                "\nEstimation de fiabilité indisponible."
                if settings.app.language == Language.FR
                else "\nReliability estimate unavailable."
            )
        elif settings.app.language == Language.FR:
            output += (
                f"\nEstimation de fiabilité observée · {record.estimate.posterior.mean}"
            )
        else:
            output += f"\nEstimated reliability · {record.estimate.posterior.mean}"
    artifacts = None
    if graph_directory is not None:
        artifacts = _graphs(
            answer.solution(), graph_directory, graph_formats, sample=sample_graphs
        )
        if structured:
            payload = json.loads(output)
            payload["graph_export"] = artifacts
            output = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    print(output, flush=True)
    if artifacts is not None:
        if not structured:
            _print_graphs(artifacts)
        if artifacts["status"] == "error" and answer.status == "solved":
            return 4
    return {
        "solved": 0,
        "backend_unavailable": 3,
        "resource_limit": 4,
        "validation_failed": 4,
        "internal_error": 4,
    }.get(answer.status, 2)


def _interactive(
    settings: Settings,
    *,
    trace: bool,
    no_rag: bool,
    no_tools: bool,
    excluded_tools: tuple[str, ...],
    excluded_sources: tuple[str, ...],
    policy: str,
) -> int:
    terminal = sys.stdin.isatty()
    if terminal:
        print(banner(settings), file=sys.stderr)
    limit = settings.app.max_question_chars
    while True:
        if terminal:
            print(prompt(settings), end="", file=sys.stderr, flush=True)
        line = sys.stdin.readline(limit + 2)
        if not line:
            return 0
        question = line.rstrip("\r\n")
        if len(question) > limit:
            _solve(
                question,
                settings,
                trace=trace,
                no_rag=no_rag,
                no_tools=no_tools,
                excluded_tools=excluded_tools,
                excluded_sources=excluded_sources,
                policy=policy,
            )
            while line and not line.endswith("\n"):
                line = sys.stdin.readline(limit + 2)
        elif question.strip() == "/quit":
            return 0
        elif question.strip():
            if (
                _solve(
                    question,
                    settings,
                    trace=trace,
                    no_rag=no_rag,
                    no_tools=no_tools,
                    excluded_tools=excluded_tools,
                    excluded_sources=excluded_sources,
                    policy=policy,
                )
                == 3
            ):
                return 3


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="alea",
        description=(
            "ALEA is an academic project at ENSA Khouribga. Its goal is to solve "
            "probability exercises using course references and verifiable "
            "calculations. Inspect course retrieval and configuration offline."
        ),
        epilog="Try `alea check-config --profile mock --format json`.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=[
            "check-config",
            "retrieve",
            "coverage",
            "solve",
            "interactive",
            "diagnose",
            "inspect",
            "render-graphs",
        ],
        help="Solve or diagnose inference, check settings, or inspect retrieval.",
    )
    parser.add_argument("--default-profile", help=argparse.SUPPRESS)
    parser.add_argument("--auth-only", action="store_true", help="Only list models.")
    parser.add_argument(
        "--allow-profile",
        action="append",
        default=[],
        help="Authorize an additional configured profile for the terminal session.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        metavar="FILE",
        help="Read settings from this TOML file (overrides ALEA_CONFIG).",
    )
    parser.add_argument(
        "--profile",
        metavar="NAME",
        help="Select a configuration profile (overrides ALEA_PROFILE).",
    )
    parser.add_argument(
        "--set",
        dest="settings",
        action="append",
        nargs=2,
        metavar=("SECTION.KEY", "VALUE"),
        default=[],
        help="Override a setting, e.g. --set app.language en. Repeat as needed.",
    )
    parser.add_argument(
        "--format",
        choices=list(OutputFormat),
        help="Choose text or JSON output. Takes priority over --set app.output_format.",
    )
    parser.add_argument(
        "--demo",
        choices=DEMO_QUESTIONS,
        help="Select a scripted mock question for solve.",
    )
    parser.add_argument("question", nargs="?", help="Question text (or stdin).")
    parser.add_argument("--trace", action=argparse.BooleanOptionalAction)
    parser.add_argument(
        "--no-rag",
        action="store_true",
        help="Disable knowledge retrieval for this run.",
    )
    parser.add_argument(
        "--no-tools",
        action="store_true",
        help="Disable mathematical tools for this run.",
    )
    parser.add_argument("--exclude-tool", action="append", default=[], metavar="NAME")
    parser.add_argument("--exclude-source", action="append", default=[], metavar="ID")
    parser.add_argument(
        "--policy", choices=("verified", "experimental"), default="verified"
    )
    parser.add_argument(
        "--graphs",
        action=argparse.BooleanOptionalAction,
        help="Export graphs for solve, or disable export explicitly.",
    )
    parser.add_argument("--graph-dir", type=Path, default=Path("runs/graphs"))
    parser.add_argument(
        "--graph-format",
        action="append",
        choices=("png", "svg"),
        help="Select PNG or SVG. Repeat for both formats.",
    )
    parser.add_argument(
        "--sample-graphs",
        action="store_true",
        help="Explicitly sample authorized continuous tools for a graph.",
    )
    parser.add_argument(
        "--observations",
        action="store_true",
        help="Identify saved histogram and convergence data as observations.",
    )
    args = parser.parse_intermixed_args(argv)
    command = args.command or ("interactive" if sys.stdin.isatty() else "solve")
    if (
        command not in ("retrieve", "solve", "render-graphs")
        and args.question is not None
    ):
        parser.error("Only retrieve, solve and render-graphs accept a positional input")
    if args.observations and command != "render-graphs":
        parser.error("--observations requires render-graphs")
    if args.sample_graphs and not (
        command == "render-graphs" or (command == "solve" and args.graphs)
    ):
        parser.error("--sample-graphs requires render-graphs or solve --graphs")
    if args.graphs is not None and command not in ("solve", "render-graphs"):
        parser.error("--graphs and --no-graphs require solve or render-graphs")
    formats: tuple[Format, ...] = tuple(args.graph_format or ("png",))

    if args.demo is not None and (command != "solve" or args.question is not None):
        parser.error("--demo requires solve and supplies the question")
    try:
        if command == "render-graphs":
            if not args.question:
                parser.error("render-graphs requires a solution JSON file")
            graph_result: dict[str, object] = (
                _graphs(
                    read_solution(Path(args.question)),
                    args.graph_dir,
                    formats,
                    sample=args.sample_graphs,
                    observations=args.observations,
                )
                if args.graphs is not False
                else {"status": "disabled", "artifacts": []}
            )
            if args.format == OutputFormat.JSON:
                print(json.dumps({"graph_export": graph_result}, ensure_ascii=False))
            elif graph_result["status"] != "disabled":
                _print_graphs(graph_result)
            return 4 if graph_result["status"] == "error" else 0
        overrides = dict(args.settings)
        if args.format is not None:
            overrides["app.output_format"] = args.format
        try:
            settings = load_settings(
                args.config,
                profile=args.profile,
                default_profile=args.default_profile,
                overrides=overrides,
            )
        except ConfigError as error:
            parser.error(str(error))

        if command == "diagnose":
            diagnostic = diagnose(settings, auth_only=args.auth_only)
            structured = settings.app.output_format == OutputFormat.JSON
            print(
                json.dumps(
                    diagnostic, ensure_ascii=False, indent=None if structured else 2
                )
            )
            return 0 if diagnostic["status"] == "solved" else 3
        if command == "interactive":
            if sys.stdin.isatty() and settings.app.output_format == OutputFormat.TEXT:
                profiles = {
                    name: load_settings(args.config, profile=name, overrides=overrides)
                    for name in args.allow_profile
                    if name != settings.profile
                }
                return run_terminal(
                    settings,
                    {settings.profile: settings, **profiles},
                    trace=args.trace is True,
                    no_rag=args.no_rag,
                    no_tools=args.no_tools,
                    excluded_tools=tuple(args.exclude_tool),
                    excluded_sources=tuple(args.exclude_source),
                    policy=args.policy,
                )
            return _interactive(
                settings,
                trace=args.trace is True,
                no_rag=args.no_rag,
                no_tools=args.no_tools,
                excluded_tools=tuple(args.exclude_tool),
                excluded_sources=tuple(args.exclude_source),
                policy=args.policy,
            )
        if command == "inspect":
            selected = TOOL_REGISTRY.excluding(tuple(args.exclude_tool))
            if args.no_tools:
                selected = TOOL_REGISTRY.excluding(tuple(TOOL_REGISTRY))
            _, concepts = (
                load_corpus(settings.rag.course_path) if not args.no_rag else ("", [])
            )
            selected_concepts = [
                concept.source_id
                for concept in concepts
                if concept.source_id not in args.exclude_source
            ]
            documents = {
                concept.file
                for concept in concepts
                if concept.source_id in selected_concepts
            }
            payload = {
                "tool_count": len(selected),
                "tools": sorted(selected),
                "source_count": len(documents),
                "concept_count": len(selected_concepts),
                "source_ids": sorted(selected_concepts),
                "provider": settings.model.backend,
                "profile": settings.profile,
            }
            if settings.app.output_format == OutputFormat.JSON:
                print(json.dumps(payload, ensure_ascii=False))
            else:
                print(f"Tools: {len(selected)}")
                print(
                    f"Knowledge sources: {len(documents)} documents, "
                    f"{len(selected_concepts)} concepts"
                )
                print(f"Provider: {settings.model.backend} ({settings.profile})")
            return 0
        if command == "coverage":
            rows = coverage(settings.rag)
            if settings.app.output_format == OutputFormat.JSON:
                print(json.dumps(rows))
            else:
                for source_id, tools in rows.items():
                    print(source_id, ", ".join(tools) or "—")
            return 0
        if command in ("retrieve", "solve"):
            question = DEMO_QUESTIONS[args.demo] if args.demo else args.question
            if question is None:
                question = sys.stdin.read(settings.app.max_question_chars + 1)
            if (
                command == "retrieve"
                and len(question) > settings.app.max_question_chars
            ):
                parser.error("Question exceeds app.max_question_chars")
            if command == "solve":
                return _solve(
                    question,
                    settings,
                    trace=(
                        args.trace
                        if args.trace is not None
                        else settings.app.output_format == OutputFormat.JSON
                    ),
                    no_rag=args.no_rag,
                    no_tools=args.no_tools,
                    excluded_tools=tuple(args.exclude_tool),
                    excluded_sources=tuple(args.exclude_source),
                    policy=args.policy,
                    graph_directory=args.graph_dir if args.graphs else None,
                    graph_formats=formats,
                    sample_graphs=args.sample_graphs,
                )
            result = retrieve(question, settings.rag)
            if settings.app.output_format == OutputFormat.JSON:
                print(json.dumps(asdict(result), ensure_ascii=False))
            else:
                print(result.status)
                for hit in result.hits:
                    c = hit.concept
                    print(f"{hit.score:.4f}  {c.source_id}  {c.title}")
                    print(f"  {c.file}  {c.source} [{c.verification}]")
                print("Outils / Tools:", ", ".join(t.id for t in result.tools) or "—")
            return 2 if result.status == "empty_query" else 0
    except KeyboardInterrupt:
        if sys.stdin.isatty():
            print(file=sys.stderr)
        return 130
    except (OSError, ValueError) as error:
        parser.error(str(error))

    if settings.app.output_format == OutputFormat.JSON:
        print(
            json.dumps(
                {
                    "status": "config_valid",
                    "profile": settings.profile,
                    "backend": settings.model.backend,
                }
            )
        )
    elif settings.app.language == Language.FR:
        print(
            f"Configuration valide (profil {settings.profile}, "
            f"moteur {settings.model.backend})."
        )
    else:
        print(
            f"Valid configuration (profile {settings.profile}, "
            f"backend {settings.model.backend})."
        )
    return 0
