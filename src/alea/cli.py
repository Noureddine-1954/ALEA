"""Command-line interface for ALEA."""

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from alea.config import ConfigError, load_settings
from alea.settings import Language, OutputFormat


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="alea",
        description=(
            "ALEA is an academic project at ENSA Khouribga. Its goal is to solve "
            "probability exercises using course references and verifiable "
            "calculations. The current CLI validates configuration offline."
        ),
        epilog="Try `alea check-config --profile mock --format json`.",
    )
    parser.add_argument(
        "command",
        choices=["check-config"],
        help="Validate settings and report the selected profile and backend.",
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
    args = parser.parse_args(argv)
    overrides = dict(args.settings)
    if args.format is not None:
        overrides["app.output_format"] = args.format
    try:
        settings = load_settings(args.config, profile=args.profile, overrides=overrides)
    except ConfigError as error:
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
