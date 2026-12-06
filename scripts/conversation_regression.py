"""Replay public development exercises with an explicitly enabled real model."""

import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path
from time import monotonic

from alea.agent import solve
from alea.agent.explain import answer_summary, explanation
from alea.agent.http_provider import ChatProvider
from alea.config import load_settings
from alea.conversation import Turn, followup_history
from alea.diagnostics import diagnose
from alea.settings import Backend, Settings
from alea.solution_adapter import exercise_from_answer
from alea.tutor import tutor_reply

COINS = (
    Turn("La probabilité de tomber sur pile ou face", "1"),
    Turn("La probabilité de tomber sur pile et face", "0"),
)
SETUP = (
    "Une urne contient 10 boules indiscernables au toucher : "
    "5 boules rouges, 3 boules bleues et 2 boules vertes.\n\n"
    "On tire simultanément 3 boules au hasard dans l'urne."
)
FIRST = "Quelle est la probabilité d'obtenir exactement une boule de chaque couleur ?"
SECOND = (
    "Sachant que le tirage contient au moins une boule verte, quelle est la "
    "probabilité d'obtenir au moins deux boules rouges ?"
)
URN = f"{SETUP}\n\nQuestions :\n1. {FIRST}\n2. {SECOND}"
FOLLOWUP = Turn(
    "On lance trois fois une pièce équilibrée, indépendamment. "
    "Quelle est la probabilité d’obtenir exactement deux piles ?"
)
CASES = (
    ("coin_union", COINS[0].question, ()),
    ("coin_intersection", COINS[1].question, COINS[:1]),
    ("urn_conversation", URN, COINS),
    ("urn_fresh", URN, ()),
    ("urn_first", f"{SETUP}\n\n{FIRST}", ()),
    ("urn_second", f"{SETUP}\n\n{SECOND}", ()),
    (
        "cards",
        "Un paquet contient 6 cartes jaunes, 4 violettes et 3 noires. "
        "On tire simultanément 4 cartes uniformément.\n"
        "1. Calculez la probabilité d’obtenir exactement deux cartes jaunes.\n"
        "2. Sachant qu’il y a au moins une carte noire, calculez la probabilité "
        "d’obtenir exactement deux cartes jaunes.",
        (),
    ),
    ("combinatorics", "Combien de jurys de 4 personnes peut-on former parmi 11 ?", ()),
    (
        "independence",
        "A et B sont indépendants, P(A)=2/7 et P(B)=3/8. Calculez P(A ∩ B).",
        (),
    ),
    (
        "bayes",
        "Deux machines produisent 2/3 et 1/3 des pièces. Leurs taux de défaut sont "
        "1/20 et 1/5. Quelle est la probabilité qu’une pièce défectueuse "
        "choisie au hasard provienne de la seconde machine ?",
        (),
    ),
    ("discrete", FOLLOWUP.question, ()),
    ("followup", "Et la probabilité d’en obtenir au moins deux ?", (FOLLOWUP,)),
    (
        "continuous",
        "X suit une loi exponentielle de taux 3. Calculez P(1/3 < X < 2/3).",
        (),
    ),
    (
        "moments",
        "X vaut -2 avec probabilité 1/4, 0 avec probabilité 1/2 et 4 sinon.\n"
        "1. Calculez son espérance.\n2. Calculez sa variance.",
        (),
    ),
    ("ambiguity", "Quelle est la probabilité d’obtenir exactement deux piles ?", ()),
)


def tutor_pilot(settings: Settings) -> int:
    """One bounded conversational sequence, separate from paired A–D trials."""
    settings = replace(
        settings,
        agent=replace(settings.agent, max_model_calls=1, max_retries=0),
        model=replace(settings.model, rate_limit_retries=0),
    )
    turns: list[Turn] = []
    provider = ChatProvider(settings)
    questions = (
        "Bonjour !",
        "Qui es-tu ?",
        "Explique-moi la loi binomiale.",
        "Donne-moi un exemple.",
        "Et si on répète l’expérience 11 fois ?",
        "Quels rôles jouent l’indépendance et la probabilité constante "
        "dans la dérivation ?",
        "Quelle est la probabilité d’obtenir exactement deux succès ?",
        FOLLOWUP.question,
        "Et la probabilité d’en obtenir au moins deux ?",
    )
    for number, question in enumerate(questions, 1):
        before = len(provider.calls)
        began = monotonic()
        answer = tutor_reply(question, settings, tuple(turns), provider=provider)
        summary = answer_summary(answer)
        turns.append(Turn(question, summary, answer.tutor_state))
        print(
            json.dumps(
                {
                    "protocol": "production-tutor-screening",
                    "turn": number,
                    "question": question,
                    "status": answer.status,
                    "source": answer.provider,
                    "history_turns": answer.context_turns,
                    "elapsed_seconds": monotonic() - began,
                    "calls": [asdict(call) for call in provider.calls[before:]],
                    "diagnostic": answer.diagnostic,
                    "checked_summary": summary,
                    "presentation": explanation(answer, settings.app.language),
                    "review": "pending",
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        if answer.status == "backend_unavailable":
            return 3
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default="groq")
    parser.add_argument("--allow-network", action="store_true")
    parser.add_argument("--tutor-pilot", action="store_true")
    parser.add_argument("--case", choices=[row[0] for row in CASES], action="append")
    parser.add_argument(
        "--forward-history",
        action="store_true",
        help="Forward fixture history without the conversational context filter.",
    )
    args = parser.parse_args()
    settings = load_settings(
        Path("config/default.toml"),
        profile=args.profile,
        overrides={
            "remote.allow_network": str(args.allow_network).lower(),
            "remote.allow_paid_requests": "false",
            "app.language": "fr",
        },
    )
    if settings.model.backend == Backend.MOCK:
        parser.error("Select a real inference profile.")
    if args.tutor_pilot and (args.case or args.forward_history):
        parser.error("The tutor pilot uses its own fixed conversation.")
    if settings.model.backend == Backend.OPENAI_COMPATIBLE and not args.allow_network:
        parser.error("Remote pilots require explicit --allow-network.")
    probe = diagnose(settings, auth_only=True)
    print(json.dumps({"probe": probe}, ensure_ascii=False), flush=True)
    if probe["status"] != "solved":
        return 3
    if args.tutor_pilot:
        return tutor_pilot(settings)
    for identifier, question, turns in CASES:
        if args.case and identifier not in args.case:
            continue
        history = turns if args.forward_history else followup_history(question, turns)
        provider = ChatProvider(settings)
        began = monotonic()
        answer = solve(question, settings, provider, history=history)
        seconds = monotonic() - began
        exercise = exercise_from_answer(answer)
        print(
            json.dumps(
                {
                    "case": identifier,
                    "history_turns": len(history),
                    "status": exercise.status if exercise else answer.status,
                    "elapsed_seconds": seconds,
                    "planning_attempts": answer.attempts,
                    "valid_plans": answer.valid_plans,
                    "diagnostic": answer.diagnostic,
                    "calls": [asdict(call) for call in provider.calls],
                    "checked_summary": answer_summary(answer),
                    "solution": asdict(exercise or answer.solution()),
                    "presentation": explanation(answer, settings.app.language),
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
        if answer.diagnostic and answer.diagnostic["category"] in {
            "authentication",
            "rate_limit",
            "request_rejected",
        }:
            return 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
