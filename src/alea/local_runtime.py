"""Find an installed Ollama model and manage a private daemon when needed."""

import os
import shutil
import socket
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import replace
from subprocess import Popen, TimeoutExpired
from tempfile import TemporaryFile
from time import monotonic, sleep
from urllib.parse import urlsplit

from alea.agent.http_provider import LOOPBACK, ChatProvider
from alea.agent.provider import ProviderError
from alea.settings import Backend, Settings


def _installed(settings: Settings, timeout: float) -> bool | None:
    try:
        digest = (
            ChatProvider(settings).ollama_models(timeout=timeout).get(settings.model.id)
        )
    except ProviderError as error:
        if error.diagnostic and error.diagnostic.get("category") in {
            "connection",
            "timeout",
        }:
            return None
        raise
    if digest and settings.model.revision and digest != settings.model.revision:
        raise ValueError("The installed Ollama model does not match model.revision.")
    return bool(digest)


@contextmanager
def local_ollama(settings: Settings) -> Iterator[Settings]:
    """Use the configured service or start one with the current user's cache."""
    model = settings.model
    if (
        model.backend != Backend.OLLAMA
        or urlsplit(model.base_url).hostname not in LOOPBACK
        or settings.remote.allow_network
        or settings.remote.allow_paid_requests
        or model.billable
    ):
        raise ValueError("Local launch requires nonbillable Ollama on loopback.")
    if _installed(settings, 2):
        yield settings
        return

    executable = shutil.which("ollama")
    if executable is None:
        raise ValueError("Install Ollama and make the model available locally first.")
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        host, port = listener.getsockname()
    endpoint = f"{host}:{port}"
    managed = replace(settings, model=replace(model, base_url=f"http://{endpoint}"))
    env = dict(
        os.environ,
        OLLAMA_HOST=endpoint,
        OLLAMA_NO_CLOUD="1",
        OLLAMA_NOPRUNE="1",
        OLLAMA_NUM_PARALLEL="1",
        OLLAMA_MAX_LOADED_MODELS="1",
    )
    with TemporaryFile() as log:
        debug = env.get("OLLAMA_DEBUG", "").lower() in {"1", "true"}
        daemon = Popen(
            [executable, "serve"],
            env=env,
            stdout=None if debug else log,
            stderr=None if debug else log,
        )
        try:
            deadline = monotonic() + 15
            while daemon.poll() is None:
                installed = _installed(managed, 1)
                if installed:
                    break
                if installed is False:
                    raise ValueError(
                        f"Ollama model {model.id!r} is missing. "
                        "Install it in your local Ollama cache, then retry."
                    )
                if monotonic() >= deadline:
                    raise ValueError("Ollama did not start within 15 seconds.")
                sleep(0.2)
            else:
                log.seek(max(0, log.tell() - 2048))
                details = log.read().decode("utf-8", errors="replace").strip()
                raise ValueError(f"Ollama exited during startup. {details}")
            yield managed
        finally:
            if daemon.poll() is None:
                daemon.terminate()
                try:
                    daemon.wait(timeout=5)
                except TimeoutExpired:
                    daemon.kill()
                    daemon.wait()
