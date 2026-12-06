"""Keep automated tests independent of workstation inference settings."""

import os

import pytest


@pytest.fixture(autouse=True)
def isolate_provider_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in tuple(os.environ):
        if name.startswith("ALEA_") or name in {
            "GROQ_API_KEY",
            "OPENAI_API_KEY",
            "HF_TOKEN",
            "OLLAMA_HOST",
            "OLLAMA_API_KEY",
        }:
            monkeypatch.delenv(name)
    monkeypatch.setenv("GROQ_API_KEY", "")
