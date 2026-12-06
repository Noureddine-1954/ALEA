"""Choose a project profile and optionally store a fresh Groq credential."""

import argparse
import getpass
import json
import os
import sys
import warnings
from pathlib import Path
from tempfile import NamedTemporaryFile

from alea.config import PREFERENCES, load_settings
from alea.credentials import CREDENTIAL, save_token, valid_token
from alea.diagnostics import diagnose
from alea.settings import Backend


def select(profile: str) -> int:
    if profile == "groq":
        if input("Allow this project to send questions to Groq? [y/N] ").lower() != "y":
            return 2
        settings = load_settings(
            profile="groq", environ={}, overrides={"remote.allow_network": "true"}
        )
        token = os.environ.get("GROQ_API_KEY")
        if token is None:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                token = getpass.getpass(
                    "Fresh Groq API key (Enter to test an existing saved key): "
                )
        if token:
            if not valid_token(token):
                raise ValueError("Invalid credential format.")
            previous = os.environ.get("GROQ_API_KEY")
            try:
                os.environ["GROQ_API_KEY"] = token
                report = diagnose(settings, auth_only=True)
            finally:
                if previous is None:
                    os.environ.pop("GROQ_API_KEY", None)
                else:
                    os.environ["GROQ_API_KEY"] = previous
        else:
            report = diagnose(settings, auth_only=True)
        if report["status"] != "solved":
            diagnostic = report.get("diagnostic")
            detail = diagnostic.get("message") if isinstance(diagnostic, dict) else None
            print(detail or "Groq authentication or model availability check failed.")
            print("Configuration unchanged. Check access and run make configure.")
            return 3
        if (
            token
            and input("Save key locally with owner-only permissions? [y/N] ").lower()
            == "y"
        ):
            save_token(token)
        elif token and "GROQ_API_KEY" not in os.environ:
            print(
                "The entered key was used for this check only. "
                "Future launches need an environment key or a saved key."
            )
    content = f'profile = "{profile}"\n'
    if profile == "groq":
        content += "\n[remote]\nallow_network = true\nallow_paid_requests = false\n"
    PREFERENCES.parent.mkdir(mode=0o700, exist_ok=True)
    if PREFERENCES.parent.is_symlink():
        raise ValueError("Preferences directory must not be a symlink.")
    with NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=PREFERENCES.parent, delete=False
    ) as stream:
        stream.write(content)
        temp = Path(stream.name)
    try:
        temp.replace(PREFERENCES)
    finally:
        temp.unlink(missing_ok=True)
    print(f"Selected {profile}. Run make run.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("gateway", "mock", "local", "groq"))
    parser.add_argument("--remove-key", action="store_true")
    parser.add_argument("--doctor", action="store_true")
    args = parser.parse_args()
    try:
        if args.doctor:
            settings = load_settings(profile=args.profile, default_profile="gateway")
            if settings.model.backend == Backend.MOCK:
                print("Offline mock profile selected. There is no endpoint to test.")
                return 0
            report = diagnose(settings, auth_only=True)
            print(json.dumps(report, ensure_ascii=False, indent=2))
            return 0 if report["status"] == "solved" else 3
        if args.remove_key:
            CREDENTIAL.unlink(missing_ok=True)
            print("Saved key removed. Environment credentials are unaffected.")
            return 0
        if not sys.stdin.isatty() and args.profile in (None, "groq"):
            print("Use a terminal for provider setup, or select --profile mock/local.")
            return 2
        profile = (
            args.profile
            or input("Provider [gateway, mock, local, groq]: ").strip().lower()
        )
        if profile not in {"gateway", "mock", "local", "groq"}:
            print("Choose gateway, mock, local or groq. Configuration unchanged.")
            return 2
        if profile == "local":
            report = diagnose(
                load_settings(profile="local", environ={}), auth_only=True
            )
            if report["status"] != "solved":
                print("Start the llama.cpp server described in the README and retry.")
                return 3
        return select(profile)
    except (OSError, ValueError, EOFError, getpass.GetPassWarning):
        print(
            "Could not configure ALEA. Check permissions and use "
            "an interactive terminal."
        )
        return 2
    except KeyboardInterrupt:
        print("\nSetup cancelled.")
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
