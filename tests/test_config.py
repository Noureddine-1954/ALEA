import json
import os
from pathlib import Path

import pytest

from alea import cli
from alea.config import ConfigError, load_settings
from alea.settings import Backend, Language

ROOT = Path(__file__).resolve().parents[1]


def test_repository_config_matches_standalone_defaults(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(ROOT)
    settings = load_settings(environ={})
    assert settings.profile == "mock"
    assert settings.model.backend is Backend.MOCK
    assert settings.model.id == ""
    assert not settings.remote.allow_network
    assert not settings.remote.allow_paid_requests
    assert settings.rag.course_path == ROOT / "knowledge/cours.md"
    assert settings.rag.course_path.is_file()

    # A standalone installation can use built-ins from any working directory.
    monkeypatch.chdir(tmp_path)
    standalone = load_settings(environ={})
    assert standalone.model == settings.model
    assert standalone.app == settings.app
    assert standalone.rag.course_path == tmp_path / "knowledge/cours.md"


def test_precedence_and_paths(tmp_path: Path) -> None:
    base = tmp_path / "base.toml"
    base.write_text('profile = "test"\n[app]\nmax_question_chars = 99\nlanguage = "en"')
    profiles = tmp_path / "profiles"
    profiles.mkdir()
    (profiles / "test.toml").write_text(
        '[app]\nmax_question_chars = 70\n[rag]\ncourse_path = "cours.md"'
    )
    env = {"ALEA_CONFIG": str(base)}
    settings = load_settings(environ=env)
    assert settings.app.language is Language.EN
    assert settings.app.max_question_chars == 70
    assert settings.rag.course_path == tmp_path / "cours.md"
    env["ALEA_APP__MAX_QUESTION_CHARS"] = "50"
    assert load_settings(environ=env).app.max_question_chars == 50
    assert (
        load_settings(
            environ=env, overrides={"app.max_question_chars": "24"}
        ).app.max_question_chars
        == 24
    )
    env["ALEA_PROFILE"] = "mock"
    assert load_settings(environ=env).profile == "mock"
    assert load_settings(profile="test", environ=env).profile == "test"
    env["ALEA_CONFIG"] = str(tmp_path / "missing")
    assert load_settings(base, environ=env).profile == "mock"


@pytest.mark.parametrize(
    ("document", "error"),
    [
        ("[app", "Invalid UTF-8 TOML"),
        ("[unknown]", "Unknown section"),
        ("[app]\nmisspelled = 1", "Unknown setting"),
        ("[app]\nmax_question_chars = true", "expected an integer"),
        ('[app]\nmax_question_chars = "42"', "expected an integer"),
        ('[app]\nlanguage = "xx"', "expected one of"),
        ("[rag]\ntop_k = 0", "expected a value >="),
        ("[math]\nfloat_abs_tol = nan", "expected a finite number"),
        ('[theme]\nprimary = "navy"', "expected a value matching"),
        ("[model]\ncontext_window = 3", "exceeds model.context_window"),
        (
            '[model]\nbase_url = "https://user:secret@example.org"',
            "without credentials",
        ),
        ('profile = "../other"', "Invalid profile name"),
        ('profile = "missing"', "Missing configuration file"),
    ],
)
def test_invalid_config(tmp_path: Path, document: str, error: str) -> None:
    base = tmp_path / "base.toml"
    base.write_text(document)
    with pytest.raises(ConfigError, match=error):
        load_settings(base, environ={})


def test_cli_overrides_and_diagnostics(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.chdir(tmp_path)
    for name in list(os.environ):
        if name.startswith("ALEA_"):
            monkeypatch.delenv(name)
    monkeypatch.setenv("ALEA_API_KEY", "private-test-value")
    assert (
        cli.main(
            ["check-config", "--format", "json", "--set", "app.output_format", "text"]
        )
        == 0
    )
    output = capsys.readouterr()
    assert json.loads(output.out) == {
        "status": "config_valid",
        "profile": "mock",
        "backend": "mock",
    }
    assert output.err == ""
    monkeypatch.setenv("ALEA_MODEL__THINKING", "sometimes")
    with pytest.raises(SystemExit) as error:
        cli.main(["check-config"])
    assert error.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "model.thinking" in output.err
    assert "private-test-value" not in output.err
