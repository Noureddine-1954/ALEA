"""Load and validate ALEA settings without starting any application services."""

import math
import os
import re
import tomllib
from collections.abc import Mapping
from dataclasses import fields, replace
from enum import StrEnum
from pathlib import Path
from urllib.parse import urlsplit

from alea.settings import Backend, Settings

PREFERENCES = Path(".alea/profile.toml")


class ConfigError(ValueError):
    """The configuration could not be read or validated."""


def _read(path: Path, *, optional: bool) -> dict[str, object] | None:
    try:
        with path.open("rb") as stream:
            return tomllib.load(stream)
    except FileNotFoundError as error:
        if optional:
            return None
        raise ConfigError(f"Missing configuration file: {path}") from error
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ConfigError(f"Invalid UTF-8 TOML in {path}") from error
    except OSError as error:
        raise ConfigError(f"Cannot read configuration file: {path}") from error


def _flatten(document: Mapping[str, object], path: Path) -> dict[str, object]:
    values: dict[str, object] = {}
    sections = {item.name for item in fields(Settings)} - {"profile"}
    for section, table in document.items():
        if section not in sections or not isinstance(table, dict):
            raise ConfigError(
                f"Unknown section or expected table [{section}] in {path}"
            )
        values.update({f"{section}.{key}": value for key, value in table.items()})
    return values


def _resolve_path(raw: object, base: Path) -> Path:
    if not isinstance(raw, (str, Path)) or not str(raw).strip() or "\0" in str(raw):
        raise ValueError("expected a filesystem path")
    try:
        return (base / raw).resolve()
    except (OSError, RuntimeError) as error:
        raise ValueError("could not resolve filesystem path") from error


def _value(raw: object, default: object, *, text: bool, base: Path) -> object:
    if isinstance(default, StrEnum):
        if not isinstance(raw, str) or raw not in tuple(type(default)):
            raise ValueError("expected one of " + ", ".join(type(default)))
        return type(default)(raw)
    if isinstance(default, Path):
        return _resolve_path(raw, base)
    if isinstance(default, bool):
        if isinstance(raw, bool):
            return raw
        if text and isinstance(raw, str) and raw.lower() in {"true", "false"}:
            return raw.lower() == "true"
        raise ValueError("expected true or false")
    if isinstance(default, int):
        if text and isinstance(raw, str):
            try:
                return int(raw)
            except ValueError:
                pass
        if type(raw) is int:
            return raw
        raise ValueError("expected an integer")
    if isinstance(default, float):
        if isinstance(raw, (int, float)) or (text and isinstance(raw, str)):
            try:
                number = float(raw)
                if not isinstance(raw, bool) and math.isfinite(number):
                    return number
            except (OverflowError, ValueError):
                pass
        raise ValueError("expected a finite number")
    if isinstance(raw, str):
        return raw
    raise ValueError("expected a string")


def load_settings(
    config_path: Path | None = None,
    *,
    profile: str | None = None,
    default_profile: str | None = None,
    environ: Mapping[str, str] | None = None,
    overrides: Mapping[str, str] | None = None,
) -> Settings:
    """Apply defaults, base TOML, profile TOML, environment and CLI in order."""
    env = os.environ if environ is None else environ
    explicit_path = config_path if config_path is not None else env.get("ALEA_CONFIG")
    path = Path(
        explicit_path if explicit_path is not None else "config/default.toml"
    ).absolute()
    document = _read(path, optional=explicit_path is None)
    base = Path.cwd() if document is None else path.parent
    document = document or {}

    defaults = Settings()
    file_profile = document.pop("profile", defaults.profile)
    if explicit_path is None and default_profile is not None:
        file_profile = default_profile
    local_path = PREFERENCES
    local = (
        _read(local_path, optional=True)
        if environ is None and path == Path("config/default.toml").absolute()
        else None
    )
    local_profile = local.pop("profile", None) if local is not None else None
    if local_profile is not None:
        file_profile = local_profile
    selected = profile if profile is not None else env.get("ALEA_PROFILE", file_profile)
    if not isinstance(selected, str) or not re.fullmatch(r"[a-z][a-z0-9_-]*", selected):
        raise ConfigError(
            "Invalid profile name (use lowercase letters, digits, - or _)"
        )
    values = _flatten(document, path)
    profile_path = path.parent / "profiles" / f"{selected}.toml"
    profile_doc = _read(profile_path, optional=selected == defaults.profile)
    if profile_doc is None:
        values.update(
            {
                "model.backend": defaults.model.backend,
                "remote.allow_network": defaults.remote.allow_network,
                "remote.allow_paid_requests": defaults.remote.allow_paid_requests,
                "remote.max_cost_usd": defaults.remote.max_cost_usd,
            }
        )
    else:
        values.update(_flatten(profile_doc, profile_path))

    if local is not None and selected == local_profile:
        values.update(_flatten(local, local_path))

    text_values = {
        name.removeprefix("ALEA_").lower().replace("__", ".", 1): value
        for name, value in env.items()
        if name.startswith("ALEA_") and "__" in name
    }
    text_values.update(overrides or {})
    remaining = set(values) | set(text_values)
    settings = replace(defaults, profile=selected)
    for section in fields(Settings):
        if section.name == "profile":
            continue
        group = getattr(defaults, section.name)
        validated: dict[str, object] = {}
        for item in fields(group):
            key = f"{section.name}.{item.name}"
            remaining.discard(key)
            default = getattr(group, item.name)
            raw = text_values.get(key, values.get(key, default))
            try:
                value = _value(raw, default, text=key in text_values, base=base)
                minimum = item.metadata.get("minimum", 0)
                if isinstance(value, (int, float)) and value < minimum:
                    raise ValueError(f"expected a value >= {minimum}")
                if "maximum" in item.metadata and isinstance(value, (int, float)):
                    if value > item.metadata["maximum"]:
                        raise ValueError(
                            f"expected a value <= {item.metadata['maximum']}"
                        )
                if "pattern" in item.metadata and not re.fullmatch(
                    item.metadata["pattern"], str(value)
                ):
                    raise ValueError(
                        f"expected a value matching {item.metadata['pattern']}"
                    )
            except ValueError as error:
                raise ConfigError(f"{key}: {error}") from error
            validated[item.name] = value
        settings = replace(settings, **{section.name: replace(group, **validated)})
    if remaining:
        raise ConfigError(f"Unknown setting: {min(remaining)}")
    if settings.model.max_output_tokens > settings.model.context_window:
        raise ConfigError("model.max_output_tokens exceeds model.context_window")
    if settings.model.base_url:
        try:
            url = urlsplit(settings.model.base_url)
            if (
                url.scheme not in ("http", "https")
                or not url.hostname
                or url.username is not None
                or url.query
                or url.fragment
            ):
                raise ValueError
            # Accessing port also validates its syntax and range.
            _ = url.port
        except ValueError:
            raise ConfigError(
                "model.base_url must be an HTTP(S) URL without credentials"
            ) from None
    model = settings.model
    try:
        if model.backend == Backend.LOCAL_LLAMA and model.artifact:
            model = replace(model, artifact=str(_resolve_path(model.artifact, base)))
        if model.prompt_path:
            model = replace(
                model, prompt_path=str(_resolve_path(model.prompt_path, base))
            )
    except ValueError as error:
        raise ConfigError(f"Invalid model path: {error}") from error
    return replace(settings, model=model)
