"""Verify the local launcher without opening sockets or requiring Ollama."""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from alea import local_runtime
from alea.agent.http_provider import ChatProvider
from alea.config import load_settings

SETTINGS = load_settings(profile="ollama", environ={})


def test_reuses_installed_service(monkeypatch: pytest.MonkeyPatch) -> None:
    start = MagicMock()
    monkeypatch.setattr(
        ChatProvider,
        "ollama_models",
        lambda *a, **kw: {SETTINGS.model.id: "digest"},
    )
    monkeypatch.setattr(local_runtime, "Popen", start)
    with local_runtime.local_ollama(SETTINGS) as active:
        assert active is SETTINGS
    start.assert_not_called()


@pytest.mark.parametrize(
    ("model_available", "provision", "pull_status"),
    [(True, False, 0), (False, False, 0), (False, True, 0), (False, True, 1)],
)
def test_managed_ollama_stops_when_done(
    monkeypatch: pytest.MonkeyPatch,
    model_available: bool,
    provision: bool,
    pull_status: int,
) -> None:
    listener, daemon = MagicMock(), MagicMock()
    listener.__enter__.return_value.getsockname.return_value = ("127.0.0.1", 35353)
    daemon.poll.return_value = None
    start = MagicMock(return_value=daemon)
    installed = MagicMock(side_effect=[False, None, model_available, True])
    pull = MagicMock(return_value=SimpleNamespace(returncode=pull_status))
    monkeypatch.setattr(
        local_runtime, "socket", SimpleNamespace(socket=lambda: listener)
    )
    monkeypatch.setattr(
        local_runtime, "shutil", SimpleNamespace(which=lambda name: "/bin/ollama")
    )
    monkeypatch.setattr(local_runtime, "Popen", start)
    monkeypatch.setattr(local_runtime, "ollama_binary", lambda **kwargs: None)
    monkeypatch.setattr(local_runtime, "run", pull)
    monkeypatch.setattr(local_runtime, "_installed", installed)
    monkeypatch.setattr(local_runtime, "sleep", lambda seconds: None)
    if model_available or (provision and pull_status == 0):
        with local_runtime.local_ollama(SETTINGS, provision=provision) as active:
            assert active.model.base_url == "http://127.0.0.1:35353"
    else:
        with (
            pytest.raises(ValueError, match="is missing|Could not install"),
            local_runtime.local_ollama(SETTINGS, provision=provision),
        ):
            pytest.fail("A missing model must stop startup")
    assert start.call_args.args == (["/bin/ollama", "serve"],)
    assert start.call_args.kwargs["env"]["OLLAMA_NO_CLOUD"] == "1"
    assert start.call_args.kwargs["env"]["OLLAMA_NUM_PARALLEL"] == "1"
    if provision:
        pull.assert_called_once_with(
            ["/bin/ollama", "pull", "--", SETTINGS.model.id],
            env=start.call_args.kwargs["env"],
            check=False,
        )
    else:
        pull.assert_not_called()
    daemon.terminate.assert_called_once()
    daemon.wait.assert_called_once_with(timeout=5)


def test_local_launch_rejects_remote_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    installed = MagicMock()
    monkeypatch.setattr(local_runtime, "_installed", installed)
    settings = replace(
        SETTINGS, model=replace(SETTINGS.model, base_url="https://example.com")
    )
    with (
        pytest.raises(ValueError, match="nonbillable Ollama"),
        local_runtime.local_ollama(settings),
    ):
        pytest.fail("A remote configuration must stop startup")
    installed.assert_not_called()
