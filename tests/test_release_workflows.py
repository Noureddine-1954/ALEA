"""Public configuration and laboratory boundary regressions."""

import io
import json
import time
from dataclasses import replace
from pathlib import Path
from threading import Event
from typing import Any

import pytest

from alea.config import PREFERENCES, load_settings
from alea.credentials import CREDENTIAL, read_token, save_token
from alea.evaluation import campaign as campaigns
from alea.evaluation import run as runner
from alea.evaluation.campaign import prepare
from alea.lab import Lab, verification
from alea.web import handler_for, illustration_request


def test_configured_profile_and_explicit_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("ALEA_PROFILE", raising=False)
    monkeypatch.delenv("ALEA_CONFIG", raising=False)
    Path("config/profiles").mkdir(parents=True)
    Path("config/default.toml").touch()
    Path("config/profiles/groq.toml").touch()
    PREFERENCES.parent.mkdir()
    PREFERENCES.write_text('profile = "groq"\n[remote]\nallow_network = true\n')
    assert load_settings().profile == "groq"
    assert load_settings().remote.allow_network
    assert not load_settings(profile="mock").remote.allow_network
    monkeypatch.setenv("ALEA_REMOTE__ALLOW_NETWORK", "false")
    assert not load_settings().remote.allow_network


def test_local_key_permissions_and_symlinks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    assert read_token() == ""
    save_token("synthetic-test-key")
    assert CREDENTIAL.stat().st_mode & 0o777 == 0o600
    assert read_token() == "synthetic-test-key"
    CREDENTIAL.chmod(0o644)
    with pytest.raises(ValueError, match="private"):
        read_token()
    CREDENTIAL.unlink()
    CREDENTIAL.symlink_to(tmp_path / "missing")
    with pytest.raises(OSError):
        read_token()


def test_campaign_preview_never_enables_network() -> None:
    settings = load_settings(profile="groq", environ={})
    fields = {"profile": "groq", "preset": "development", "requests": 1000}
    with pytest.raises(ValueError, match="enabled real provider"):
        prepare(fields, {"groq": settings})
    settings = replace(settings, remote=replace(settings.remote, allow_network=True))
    campaign = prepare(fields, {"groq": settings})
    assert campaign.preview()["trials"] == 120
    assert len(campaign.selection) == 24
    with pytest.raises(ValueError, match="request ceiling"):
        prepare({**fields, "requests": 1}, {"groq": settings})
    with pytest.raises(ValueError, match="identifier"):
        campaign.job("../checkpoint", resume=True)
    with pytest.raises(ValueError, match="unchanged"):
        prepare({**fields, "preset": "held-out", "seed": 11}, {"groq": settings})


def test_verification_runs_actual_tests() -> None:
    lab = Lab()
    with pytest.raises(ValueError, match="listed"):
        verification("python --version")
    lab.start("verification", verification("math"))
    for _ in range(200):
        snapshot = lab.snapshot()
        if snapshot["state"] != "running":
            break
        time.sleep(0.05)
    else:
        lab.cancel()
        pytest.fail("Math verification did not finish")
    assert snapshot["state"] == "finished" and snapshot["exit_code"] == 0
    summary: Any = snapshot["summary"]
    assert summary["collected"] > 0 and summary["counts"]["passed"] > 0


def test_lab_post_enforces_same_origin() -> None:
    class Socket:
        def settimeout(self, timeout: float) -> None:
            pass

        def makefile(self, *args: object) -> io.BytesIO:
            body = json.dumps({"action": "verification", "group": "math"}).encode()
            return io.BytesIO(
                b"POST /api/lab HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n"
                b"Origin: https://untrusted.example\r\n"
                b"Content-Type: application/json\r\n"
                b"Content-Length: " + str(len(body)).encode() + b"\r\n\r\n" + body
            )

        def sendall(self, data: bytes) -> None:
            assert b"403 Forbidden" in data or b"Invalid local origin" in data

    lab = Lab()
    handler = handler_for(load_settings(environ={}), 8765, lab=lab)
    handler(Socket(), ("127.0.0.1", 17700), object())  # type: ignore[arg-type]
    assert lab.snapshot()["state"] == "idle"


def test_campaign_job_checkpoints_and_resumes_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = load_settings(profile="groq", environ={})
    settings = replace(settings, remote=replace(settings.remote, allow_network=True))
    campaign = prepare(
        {"preset": "custom", "profile": "groq", "modes": ["A", "E"], "count": 1},
        {"groq": settings},
    )
    monkeypatch.setattr(campaigns, "ROOT", tmp_path)
    identifier = "a" * 32
    events: list[dict[str, object]] = []
    stop = Event()
    visits = []

    def synthetic_inference(
        case: Any, mode: Any, repetition: int, *args: object, **kwargs: object
    ) -> tuple[runner.Prediction, None]:
        assert not hasattr(case, "answer")
        visits.append((case.id, mode))
        return runner.Prediction(
            case.id,
            "",
            "",
            case.language,
            mode,
            repetition,
            "",
            status="unsupported",
        ), None

    def pause_after_first(event: dict[str, object]) -> None:
        events.append(event)
        if event["kind"] == "trial":
            stop.set()

    monkeypatch.setattr(runner, "_infer", synthetic_inference)
    assert campaign.job(identifier, resume=False)(stop, pause_after_first) == 130
    assert len(visits) == 1
    assert not (tmp_path / identifier / "results.json").exists()

    stop.clear()
    assert campaign.job(identifier, resume=True)(stop, events.append) == 0
    assert {mode for _, mode in visits} == {"A", "E"} and len(visits) == 2
    report = json.loads((tmp_path / identifier / "results.json").read_bytes())
    assert len(report["predictions"]) == 2
    assert all(
        event["review"] == "pending" for event in events if event["kind"] == "trial"
    )


def test_teaching_illustration_uses_exact_posterior() -> None:
    inputs = {
        "successes": 2,
        "failures": 0,
        "alpha": 1,
        "beta": 1,
        "correct": "0",
        "incorrect": "4",
        "abstain": "1",
    }
    result = illustration_request(inputs)
    assert result["mean"] == "3/4" and result["answer_loss"] == "1"
    assert result["recommendation"] == "abstain"
    with pytest.raises(ValueError, match="fraction"):
        illustration_request({**inputs, "correct": "1e999999999"})
