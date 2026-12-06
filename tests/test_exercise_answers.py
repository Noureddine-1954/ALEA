"""Development regressions. The model responses below are synthetic plans."""

import json
from fractions import Fraction
from itertools import combinations
from pathlib import Path

import pytest

from alea.agent import solve
from alea.agent.explain import explanation
from alea.agent.provider import MockProvider
from alea.config import load_settings
from alea.conversation import Turn, followup_history
from alea.registry import TOOL_REGISTRY
from alea.retrieval import retrieve
from alea.settings import Language
from alea.solution import ExerciseSolution, Quantity, Rational
from alea.solution_adapter import exercise_from_answer
from alea.web import solve_request

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = load_settings(ROOT / "config/default.toml", environ={})
FIRST = "Quelle est la probabilité d'obtenir exactement une boule de chaque couleur ?"
SECOND = (
    "Sachant que le tirage contient au moins une boule verte, "
    "quelle est la probabilité d'obtenir au moins deux boules rouges ?"
)
URN = (
    "Une urne contient 10 boules indiscernables au toucher : "
    "5 boules rouges, 3 boules bleues et 2 boules vertes.\n"
    "On tire simultanément 3 boules au hasard dans l'urne.\n"
    f"Questions :\n1. {FIRST}\n2. {SECOND}"
)


def step(identifier: str, tool: str, **parameters: object) -> dict[str, object]:
    return {"id": identifier, "tool": tool, "args": parameters}


def ref(identifier: str) -> dict[str, str]:
    return {"ref": identifier}


def urn_plan(*, valid_second: bool = True) -> str:
    plan = {
        "status": "ready",
        "assumptions": ["Le tirage simultané est uniforme, sans remise et sans ordre."],
        "answer_ref": "one_each",
        "steps": [
            step("all_draws", "combination", n=10, k=3),
            step("one_each_count", "count_product", choices=[5, 3, 2]),
            step(
                "one_each",
                "uniform_probability",
                favorable=ref("one_each_count"),
                total=ref("all_draws"),
            ),
            step("no_green", "combination", n=8, k=3),
            step("green_draws", "subtract", a=ref("all_draws"), b=ref("no_green")),
            step("red_pair", "combination", n=5, k=2),
            step("green_red_pair", "count_product", choices=[ref("red_pair"), 2]),
            step(
                "joint",
                "uniform_probability",
                favorable=ref("green_red_pair"),
                total=ref("all_draws"),
            ),
            step(
                "green",
                "divide",
                a=ref("green_draws") if valid_second else 0,
                b=ref("all_draws"),
            ),
            step(
                "at_least_two_red",
                "conditional_probability",
                p_ab=ref("joint"),
                p_b=ref("green"),
            ),
        ],
        "outcomes": [
            {
                "question": FIRST.replace("'", "’"),
                "answer_ref": "one_each",
                "issue": "",
            },
            {"question": SECOND, "answer_ref": "at_least_two_red", "issue": ""},
        ],
    }
    if not valid_second:
        steps = plan["steps"]
        assert isinstance(steps, list)
        plan["steps"] = [steps[0], *steps[3:], *steps[1:3]]
    return json.dumps(plan)


def test_shared_plan_returns_exact_urn_results() -> None:
    population = "RRRRRBBBGG"
    draws = [tuple(population[i] for i in ids) for ids in combinations(range(10), 3)]
    green = [draw for draw in draws if "G" in draw]
    expected = [
        Fraction(sum(len(set(d)) == 3 for d in draws), len(draws)),
        Fraction(sum(d.count("R") >= 2 for d in green), len(green)),
    ]
    answer = solve(URN, SETTINGS, MockProvider(responses=(urn_plan(),)))
    exercise = exercise_from_answer(answer)
    assert exercise is not None and exercise.status == "solved"
    assert [part.result for part in exercise.parts] == [
        Quantity("probability", Rational(value.numerator, value.denominator))
        for value in expected
    ]
    assert expected == [Fraction(1, 4), Fraction(5, 16)]
    assert ExerciseSolution.loads(exercise.dumps()) == exercise
    presentation = explanation(answer, Language.FR, latex=True)
    assert r"\binom{10}{3}" in presentation and r"\frac{5}{16}" in presentation
    assert "uniform_probability" not in presentation
    assert f"### 1. {FIRST}" in presentation and f"### 2. {SECOND}" in presentation
    assert "sans remise" in presentation
    tampered = json.loads(exercise.dumps())
    tampered["parts"][1]["result"] = tampered["parts"][0]["result"]
    with pytest.raises(ValueError, match="differs"):
        ExerciseSolution.loads(json.dumps(tampered))


def test_one_failed_part_does_not_erase_independent_result() -> None:
    result = solve(
        URN, SETTINGS, MockProvider(responses=(urn_plan(valid_second=False),))
    )
    exercise = exercise_from_answer(result)
    assert exercise is not None and exercise.status == "partially_solved"
    assert exercise.solution.result is None
    assert exercise.parts[0].result == Quantity("probability", Rational(1, 4))
    assert exercise.parts[1].result is None
    assert exercise.parts[1].answer_ref is None and exercise.parts[1].issue


@pytest.mark.parametrize("question", [URN, URN.replace(" ?", ".")])
def test_numbered_exercise_cannot_silently_return_only_one_part(question: str) -> None:
    plan = json.loads(urn_plan())
    plan.pop("outcomes")
    answer = solve(question, SETTINGS, MockProvider(responses=(json.dumps(plan),)))
    assert answer.status == "validation_failed"
    assert not answer.trace and "every numbered subquestion" in answer.message


def test_browser_numbered_exercise_ignores_unrelated_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def mocked_solver(question: str, settings: object, **options: object) -> object:
        assert settings == SETTINGS
        assert options["history"] == ()
        return solve(question, SETTINGS, MockProvider(responses=(urn_plan(),)))

    monkeypatch.setattr("alea.tutor.solve", mocked_solver)
    payload = solve_request(
        {
            "question": URN,
            "language": "fr",
            "knowledge": True,
            "tools": True,
            "graphs": False,
            "history": [
                {
                    "question": "La probabilité de tomber sur pile ou face",
                    "summary": "1",
                },
                {
                    "question": "La probabilité de tomber sur pile et face",
                    "summary": "0",
                },
            ],
        },
        SETTINGS,
    )
    assert payload["exercise_status"] == "solved"
    assert payload["context_summary"] == "1: 1/4 · 2: 5/16"
    assert payload["conversation"] == {"used_turns": 0, "profile": "mock"}
    assert isinstance(presentation := payload["presentation"], str)
    assert r"\frac{1}{4}" in presentation and r"\frac{5}{16}" in presentation


@pytest.mark.parametrize("favorable", [0, 2])
def test_coin_derivation_states_single_toss_assumption(favorable: int) -> None:
    question = (
        "La probabilité de tomber sur pile "
        + ("et" if favorable == 0 else "ou")
        + " face"
    )
    plan = json.dumps(
        {
            "status": "ready",
            "answer_ref": "probability",
            "assumptions": ["On considère un seul lancer d’une pièce équilibrée."],
            "steps": [
                step("probability", "uniform_probability", favorable=favorable, total=2)
            ],
        }
    )
    result = solve(question, SETTINGS, MockProvider(responses=(plan,)))
    text = explanation(result, Language.FR, latex=True)
    assert "un seul lancer" in text
    assert (r"\Omega" if favorable else r"\varnothing") in text
    assert "équiprobables" not in text
    assert "uniform_probability" not in text
    assert result.result == favorable // 2


def test_groq_retrieval_admits_the_urn_derivation() -> None:
    settings = load_settings(ROOT / "config/default.toml", profile="groq", environ={})
    provider = MockProvider(responses=(urn_plan(),))
    answer = solve(URN, SETTINGS, provider, context=retrieve(URN, settings.rag))
    assert answer.status == "solved"
    assert len(answer.candidate_tools) <= settings.rag.max_candidate_tools
    exercise = exercise_from_answer(answer)
    assert exercise is not None
    assert [part.result for part in exercise.parts] == [
        Quantity("probability", Rational(1, 4)),
        Quantity("probability", Rational(5, 16)),
    ]
    registry = TOOL_REGISTRY.excluding(("count_product",))
    excluded = solve(
        URN,
        SETTINGS,
        provider,
        context=retrieve(URN, settings.rag, registry=registry),
        registry=registry,
    )
    assert "count_product" not in excluded.candidate_tools
    assert excluded.status != "solved"


def test_numbered_followup_can_inherit_its_shared_model() -> None:
    history = (Turn("On lance une pièce équilibrée trois fois."),)
    followup = (
        "Pour le même tirage :\n"
        "1. Calculez la probabilité de deux piles.\n"
        "2. Calculez la probabilité de trois piles."
    )
    assert followup_history(followup, history) == history
    assert followup_history(URN, history) == ()
