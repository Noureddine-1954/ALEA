"""Terminal presentation for ALEA."""

import os
import sys

from alea.settings import Language, OutputFormat, Settings

LOGO = r"""
    /\    |      _____    /\
   /__\   |      |__     /__\
  /    \  |____  |____  /    \
""".strip("\n")


def _accent(text: str, color: str, settings: Settings) -> str:
    if (
        settings.app.output_format != OutputFormat.TEXT
        or not settings.app.color
        or not sys.stderr.isatty()
        or "NO_COLOR" in os.environ
        or os.environ.get("TERM") == "dumb"
    ):
        return text
    digits = color.lstrip("#")
    rgb = ";".join(str(value) for value in bytes.fromhex(digits))
    return f"\033[38;2;{rgb}m{text}\033[0m"


def banner(settings: Settings) -> str:
    french = settings.app.language == Language.FR
    tagline = (
        "Comprendre l’incertitude. Calculer avec rigueur."
        if french
        else "Understand uncertainty. Compute with rigor."
    )
    model = settings.model.id or (
        "démonstrations scénarisées" if french else "scripted demonstrations"
    )
    # Model IDs originate in local configuration, but may contain nonprintable input.
    model = "".join(c if c.isprintable() else " " for c in model)
    brand = _accent(LOGO, settings.theme.accent, settings)
    return (
        f"ALEA\n{brand}\n{tagline}\n{settings.model.backend} · {model}\n/quit · Ctrl-D"
    )


def prompt(settings: Settings) -> str:
    return _accent("alea › ", settings.theme.accent, settings)
