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
from alea.retrieval import coverage, retrieve
from alea.settings import Language, OutputFormat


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
        choices=["check-config", "retrieve", "coverage", "solve"],
        help="Check settings, retrieve notes, inspect coverage or run a mock demo.",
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
        help="Select a configuration profile (overrides ALEA_PROFILE, default mock).",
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
    args = parser.parse_intermixed_args(argv)
    overrides = dict(args.settings)
    if args.format is not None:
        overrides["app.output_format"] = args.format
    try:
        settings = load_settings(args.config, profile=args.profile, overrides=overrides)
    except ConfigError as error:
        parser.error(str(error))

    if args.command not in ("retrieve", "solve") and args.question is not None:
        parser.error("Only retrieve and solve accept a question")
    if args.demo is not None and (args.command != "solve" or args.question is not None):
        parser.error("--demo requires solve and supplies the question")
    try:
        if args.command == "coverage":
            rows = coverage(settings.rag)
            if settings.app.output_format == OutputFormat.JSON:
                print(json.dumps(rows))
            else:
                for source_id, tools in rows.items():
                    print(source_id, ", ".join(tools) or "—")
            return 0
        if args.command in ("retrieve", "solve"):
            question = DEMO_QUESTIONS[args.demo] if args.demo else args.question
            if question is None:
                question = sys.stdin.read(settings.app.max_question_chars + 1)
            if (
                args.command == "retrieve"
                and len(question) > settings.app.max_question_chars
            ):
                parser.error("Question exceeds app.max_question_chars")
            if args.command == "solve":
                answer = solve(question, settings)
                print(
                    render(
                        answer,
                        structured=settings.app.output_format == OutputFormat.JSON,
                    )
                )
                return {
                    "solved": 0,
                    "backend_unavailable": 3,
                    "resource_limit": 4,
                    "validation_failed": 4,
                    "internal_error": 4,
                }.get(answer.status, 2)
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
