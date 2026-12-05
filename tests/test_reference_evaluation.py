"""Reference evaluation and family isolation tests without real inference."""

import json
import shutil
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from alea.agent.http_provider import ChatProvider, InferenceCall
from alea.agent.provider import Request
from alea.config import load_settings
from alea.evaluation import run as runner
from alea.evaluation.dataset import Question
from alea.evaluation.reference import (
    check_reference_split,
    development_folds,
    load_reference,
)
from alea.evaluation.reference_scoring import score_reference
from alea.settings import Language
from alea.solution import Collection, Interval, Quantity, Rational

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/evaluation/reference-v1"


def test_development_folds_without_held_out_files(tmp_path: Path) -> None:
    for name in (
        "manifest.json",
        "questions-development.jsonl",
        "keys-development.jsonl",
    ):
        shutil.copyfile(DATA / name, tmp_path / name)
    dataset = load_reference(tmp_path, "development")
    assignments = development_folds(tmp_path, folds=5, seed=42)
    assert assignments == development_folds(tmp_path, folds=5, seed=42)
    assert assignments.keys() == dataset.keys.keys()
    families: dict[str, int] = {}
    for identifier, key in dataset.keys.items():
        assert (
            families.setdefault(key.family, assignments[identifier])
            == (assignments[identifier])
        )
    assert set(families.values()) == set(range(5))
    assert assignments != development_folds(tmp_path, folds=5, seed=43)
    with pytest.raises(ValueError, match="between two folds"):
        development_folds(tmp_path, folds=1, seed=42)
    with (tmp_path / "keys-development.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("\n")
    with pytest.raises(ValueError, match="manifest mismatch"):
        load_reference(tmp_path, "development")


def test_reference_split_and_static_exclusions() -> None:
    dev = load_reference(DATA, "development")
    test = load_reference(DATA, "held-out")
    check_reference_split(dev, test)
    with pytest.raises(ValueError, match="families overlap"):
        check_reference_split(dev, dev)
    assert len(dev.questions) == 134
    assert len(test.questions) == 94
    assert sum(key.exclusion is None for key in dev.keys.values()) == 84
    assert sum(key.exclusion is None for key in test.keys.values()) == 53
    assert dev.fingerprint != test.fingerprint
    assert dev.provenance["verification"] == "provisional"


def test_numeric_scoring_and_review_are_distinct() -> None:
    dev = load_reference(DATA, "development")
    key = next(k for k in dev.keys.values() if k.exclusion is None and k.exact)
    key = replace(key, exact=Fraction(3, 7))
    assert score_reference("solved", "6/14", key) == (True, None)
    assert score_reference("solved", Quantity("probability", Rational(3, 7)), key) == (
        True,
        None,
    )
    assert score_reference("solved", "2/7", key) == (False, None)
    assert score_reference("unsupported", None, key) == (False, None)
    assert score_reference("solved", True, key) == (None, "result_requires_review")
    assert score_reference("solved", Interval("interval", 1, 3, True, False), key) == (
        None,
        "result_requires_review",
    )
    rubric = next(k for k in dev.keys.values() if k.exclusion == "mathematical_rubric")
    assert score_reference("solved", Collection("set", (1, 2)), rubric) == (
        None,
        "mathematical_rubric",
    )
    approximate = replace(key, exact=None, approximate=0.5, tolerance=(0.005, 0))
    assert score_reference("solved", "0.504", approximate) == (True, None)
    assert score_reference("solved", "0.506", approximate) == (False, None)


def test_runner_sends_question_data_and_reports_review_rows(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class SimulatedDirect:
        calls: list[InferenceCall] = []

        def complete(self, instructions: str, user_content: str, *args: object) -> str:
            payload = json.loads(user_content)
            assert set(payload) == {"question", "language"}
            seen.add((payload["language"], payload["question"]))
            assert "concise" in instructions
            return '{"status":"solved","result":"1","message":"Synthetic reply."}'

    seen: set[tuple[str, str]] = set()
    monkeypatch.setattr(runner, "ChatProvider", lambda *a, **k: SimulatedDirect())
    settings = load_settings(ROOT / "config/default.toml", profile="local", environ={})
    output = tmp_path / "result"
    runner.run(settings, "dev", ("A",), output, dataset="reference-v1")
    result = json.loads((output / "results.json").read_text(encoding="utf-8"))
    dataset = load_reference(DATA, "development")
    assert seen == {(q.language, q.question) for q in dataset.questions}
    assert result["manifest"]["dataset"] == dataset.provenance
    summary = result["metrics"]["A"]
    assert summary["automatically_scored_trials"] == 84
    assert summary["exclusions"] == {
        "challenge_rubric": 8,
        "mathematical_rubric": 38,
        "variant": 4,
    }
    for row in result["predictions"]:
        assert row["answer_verification"] == "unverified"
        assert (row["correct"] is None) == (row["scoring_exclusion"] is not None)


def test_reference_files_cannot_be_used_as_inference_context() -> None:
    settings = load_settings(ROOT / "config/default.toml", profile="local", environ={})
    settings = replace(
        settings,
        model=replace(settings.model, prompt_path=str(DATA / "keys-held-out.jsonl")),
    )
    with pytest.raises(ValueError, match="cannot serve as inference context"):
        runner.audit_reference(settings, "dev")


def test_reference_run_scores_the_typed_planned_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    question = Question(
        "synthetic-die",
        Language.FR,
        "Par équiprobabilité, quelle est la probabilité de faire 5 ou 6 sur un dé ?",
    )
    dataset = load_reference(DATA, "development")
    numeric = next(k for k in dataset.keys.values() if k.exclusion is None and k.exact)
    fixture = replace(
        dataset,
        questions=[question],
        keys={question.id: replace(numeric, exact=Fraction(1, 3))},
    )

    settings = load_settings(ROOT / "config/default.toml", profile="local", environ={})

    class SimulatedPlanner:
        calls: list[InferenceCall] = []
        name = ChatProvider(settings).name

        def generate(self, request: Request) -> str:
            assert request.question == question.question
            assert request.language == question.language
            return json.dumps(
                {
                    "status": "ready",
                    "assumptions": ["Le dé est équilibré."],
                    "answer_ref": "answer",
                    "steps": [
                        {
                            "id": "answer",
                            "tool": "uniform_probability",
                            "args": {"favorable": 2, "total": 6},
                        }
                    ],
                }
            )

    monkeypatch.setattr(runner, "audit_reference", lambda *_: ("synthetic", fixture))
    monkeypatch.setattr(runner, "ChatProvider", lambda *a, **k: SimulatedPlanner())
    output = tmp_path / "planned"
    runner.run(settings, "dev", ("C", "E"), output, dataset="reference-v1")
    result = json.loads((output / "results.json").read_text(encoding="utf-8"))
    by_mode = {row["mode"]: row for row in result["predictions"]}
    assert by_mode["C"]["solution"]["resources"]["knowledge_enabled"] is False
    assert by_mode["C"]["solution"]["resources"]["candidates"]
    row = by_mode["E"]
    assert row["correct"] is True
    assert row["answer_verification"] == "calculation_checked"
    assert row["solution"]["extensions"] == []
    assert row["solution"]["interpretation"] == "unverified"
