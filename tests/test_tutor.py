"""Offline regressions for the production conversation entry point."""

import json
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

import pytest

from alea.agent.http_provider import ChatProvider, RateLimited
from alea.agent.provider import DEMO_QUESTIONS, ProviderError, Request
from alea.config import load_settings
from alea.conversation import Turn
from alea.evaluation.moulinette_reference import calculate
from alea.settings import Language
from alea.tutor import IDENTITY, normalized, practice, tutor_reply
from alea.web import solve_request


def test_identity_scope_and_greeting_skip_transport(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = load_settings(profile="gateway", environ={})
    transport = Mock(side_effect=AssertionError("local reply"))
    monkeypatch.setattr(ChatProvider, "_request", transport)
    assert tutor_reply("Bonjour !", settings).attempts == 0
    assert tutor_reply("Qui es-tu ?", settings).message == IDENTITY
    assert "covariance" in tutor_reply("Quelles sont tes limites ?", settings).message
    en = replace(settings, app=replace(settings.app, language=Language.EN))
    assert "teaching assistant" in tutor_reply("Who are you?", en).message
    transport.assert_not_called()


def test_english_practice_keeps_answer_hidden() -> None:
    settings = load_settings(
        profile="mock", environ={}, overrides={"app.language": "en"}
    )
    answer = tutor_reply(
        "Give me an easy binomial exercise without the answer.", settings
    )
    assert answer.tutor_state == "practice:binomial"
    assert answer.message.startswith("Repeat") and "**" not in answer.message


@pytest.mark.parametrize(
    ("question", "reference"),
    [
        ("Explique-moi les combinaisons.", "COMB-COMBINATION-001"),
        ("Explique la probabilité conditionnelle.", "COND-CONDITIONAL-001"),
        ("Qu’est-ce qu’une variable aléatoire ?", "RV-LAW-001"),
        ("Explique-moi la loi binomiale.", "DIST-BINOMIAL-001"),
        ("C'est quoi une densité ?", "RV-CONTINUOUS-DENSITY-001"),
        ("Define the uniform distribution.", "DIST-UNIFORM-INTERVAL-001"),
    ],
)
def test_tutor_course_citations(question: str, reference: str) -> None:
    settings = load_settings(profile="mock", environ={})
    reply = tutor_reply(question, settings)
    assert reply.provider == "tutor"
    assert reply.direct_sources[0].source_id == reference
    assert tutor_reply(question, settings, include_knowledge=False).provider == "mock"


@pytest.mark.parametrize("topic", ["counting", "probability", "binomial", "density"])
@pytest.mark.parametrize("difficulty", ["facile", "intermédiaire", "avancé"])
def test_practice_references_and_correction(topic: str, difficulty: str) -> None:
    settings = load_settings(profile="mock", environ={})
    names = {
        "counting": "combinatoire",
        "probability": "probabilités",
        "binomial": "loi binomiale",
        "density": "densités",
    }
    question = (
        f"Donne-moi un exercice {difficulty} sur les {names[topic]} sans correction."
    )
    prompt = tutor_reply(question, settings)
    assert prompt.tutor_state == f"practice:{topic}"
    assert "**" not in prompt.message
    case = practice(topic, normalized(question))
    expected = calculate(case.tool, case.args)
    turns = (Turn(question, prompt.message, prompt.tutor_state),)
    first = tutor_reply("Un indice ?", settings, turns)
    second = tutor_reply("Un autre indice ?", settings, (*turns, Turn("Un indice ?")))
    assert first.message != second.message and "**" not in second.message
    assert (
        f"**{expected}**"
        in tutor_reply("La correction complète", settings, turns).message
    )
    assert (
        "C’est juste"
        in tutor_reply(f"J’ai trouvé {expected}.", settings, turns).message
    )
    assert (
        tutor_reply("J’ai trouvé 1/0.", settings, turns).status == "needs_clarification"
    )
    changed = (*turns, Turn("Explique la combinatoire."))
    assert tutor_reply("Un indice ?", settings, changed).status == "needs_clarification"
    assert tutor_reply("Un indice ?", settings).status == "needs_clarification"


def test_example_preserves_parameters_and_alternative_is_checked() -> None:
    settings = load_settings(profile="mock", environ={})
    initial = (Turn("Explique la loi binomiale."),)
    query = "Donne-moi un exemple."
    reply = tutor_reply(query, settings, initial)
    original = practice("binomial", normalized(query))
    turns: tuple[Turn, ...] = (*initial, Turn(query, reply.message))
    query = "Et si on répète l'expérience 11 fois ?"
    followup = tutor_reply(query, settings, turns)
    expected = calculate("binomial_pmf", {**original.args, "n": 11})
    assert (
        f"**{expected}**" in followup.message
        and f"succès {original.args['p']}" in followup.message
    )
    turns = (*turns, Turn(query, followup.message))
    alternate = tutor_reply("Une autre méthode ?", settings, turns)
    assert "Énumère" in alternate.message and f"**{expected}**" in alternate.message
    assert (
        "indépendance"
        in tutor_reply("Pourquoi cette formule ?", settings, turns).message
    )


def test_web_practice_state_and_existing_graphs(tmp_path: Path) -> None:
    settings = load_settings(profile="mock", environ={})
    settings = replace(
        settings, evaluation=replace(settings.evaluation, output_dir=tmp_path)
    )
    request = {"language": "fr", "knowledge": True, "tools": True, "graphs": False}
    question = "Donne-moi un exercice sur la loi binomiale sans correction."
    payload = solve_request({**request, "question": question}, settings)
    assert payload["provider"] == "tutor" and "solution_json" not in payload
    assert payload["tutor_state"] == "practice:binomial"
    correction = solve_request(
        {
            **request,
            "question": "La correction",
            "history": [
                {
                    "question": question,
                    "state": payload["tutor_state"],
                    "summary": payload["context_summary"],
                }
            ],
        },
        settings,
    )
    assert "C(" in str(correction["message"])
    graph = solve_request(
        {**request, "question": DEMO_QUESTIONS["normal"], "graphs": True}, settings
    )
    assert len(graph["images"]) == 2  # type: ignore[arg-type]


@pytest.mark.parametrize("category", ["timeout", "connection", "rate_limit"])
def test_unfamiliar_formulations_and_provider_failures(
    category: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = load_settings(profile="gateway", environ={})
    seen: list[Request] = []

    def generate(self: ChatProvider, request: Request) -> str:
        seen.append(request)
        if category == "rate_limit":
            raise RateLimited("3600", {"category": category})
        raise ProviderError("Unavailable", diagnostic={"category": category})

    monkeypatch.setattr(ChatProvider, "generate", generate)
    previous = (Turn("Explique la loi binomiale."),)
    reply = tutor_reply(
        "Quelle est la probabilité de deux succès ?", settings, previous
    )
    assert reply.status == "backend_unavailable" and reply.diagnostic
    assert reply.diagnostic["category"] == category
    assert len(seen) == 1 and seen[0].tutoring and not seen[0].history


@pytest.mark.parametrize(
    ("question", "status"),
    [
        ("Combien de succès ?", "needs_clarification"),
        ("Quelle est la covariance ?", "unsupported"),
    ],
)
def test_planner_stop_is_preserved(
    question: str, status: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = load_settings(profile="gateway", environ={})
    monkeypatch.setattr(
        ChatProvider,
        "generate",
        lambda *_: json.dumps({"status": status, "message": "Stop"}),
    )
    assert tutor_reply(question, settings).status == status
