"""Validate the frozen curriculum reference without using the ALEA solver."""

import hashlib
import json
import math
import re
import unicodedata
from collections import Counter
from difflib import SequenceMatcher
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
from typing import Any, cast

import pytest
from reference_oracle import analytical_value

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/evaluation/reference-v1"
CURRICULUM = ROOT / "docs/reference-curriculum.json"
SPLITS = ("development", "held-out")
QUESTION_FIELDS = {"id", "language", "question"}
KEY_FIELDS = {
    "id",
    "family_id",
    "variant_of",
    "partition",
    "chapter",
    "concept_ids",
    "difficulty",
    "category",
    "expected_model",
    "necessary_assumptions",
    "expected_behavior",
    "expected_answer",
    "exact_result",
    "approximate_result",
    "tolerance",
    "mathematical_justification",
    "verification",
}
CORE_CATEGORIES = {
    "direct_computation",
    "theory",
    "multi_step",
    "model_identification",
    "graphical",
    "edge_case",
}
CHALLENGE_BEHAVIORS = {
    "ambiguous": "request_clarification",
    "underspecified": "request_clarification",
    "invalid": "identify_invalid_premise",
    "out_of_scope": "identify_out_of_scope",
}


def _object(text: str) -> dict[str, Any]:
    row = json.loads(text)
    assert isinstance(row, dict)
    return cast(dict[str, Any], row)


def _rows(path: Path) -> list[dict[str, Any]]:
    return [_object(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(char for char in decomposed if not unicodedata.combining(char))
    return " ".join(re.findall(r"\w+", plain))


def _join() -> dict[str, tuple[dict[str, Any], dict[str, Any], str]]:
    joined: dict[str, tuple[dict[str, Any], dict[str, Any], str]] = {}
    for split in SPLITS:
        questions = _rows(DATA / f"questions-{split}.jsonl")
        keys = _rows(DATA / f"keys-{split}.jsonl")
        assert len(questions) == len(keys)
        assert {row["id"] for row in questions} == {row["id"] for row in keys}
        key_by_id = {row["id"]: row for row in keys}
        for question in questions:
            identifier = question["id"]
            assert identifier not in joined
            joined[identifier] = question, key_by_id[identifier], split
        assert len(key_by_id) == len(keys)
    return joined


def test_frozen_manifest_and_curriculum_coverage() -> None:
    manifest = _object((DATA / "manifest.json").read_text())
    curriculum = _object(CURRICULUM.read_text())
    assert manifest["schema_version"] == 1
    assert manifest["dataset_version"] == "1.0.0"
    assert manifest["curriculum_version"] == curriculum["curriculum_version"]
    assert (
        manifest["curriculum_sha256"]
        == hashlib.sha256(CURRICULUM.read_bytes()).hexdigest()
    )
    assert set(manifest["files"]) == {
        f"{kind}-{split}.jsonl" for kind in ("questions", "keys") for split in SPLITS
    }
    for filename, entry in manifest["files"].items():
        data = (DATA / filename).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"]
        assert len(data.splitlines()) == entry["rows"]
    rows = _join()
    core = [key for _, key, _ in rows.values() if key["partition"] == "core"]
    roots = [key for key in core if key["variant_of"] is None]
    challenge = [key for _, key, _ in rows.values() if key["partition"] == "challenge"]
    assert len(roots) >= 200
    assert manifest["counts"] == {
        "core": len(roots),
        "variants": len(core) - len(roots),
        "challenge": len(challenge),
        "families": len({key["family_id"] for key in roots}),
    }
    assert Counter(key["category"] for key in challenge) == {
        category: 4 for category in CHALLENGE_BEHAVIORS
    }
    assert {key["category"] for key in roots} == CORE_CATEGORIES
    assert {ref for key in roots for ref in key["concept_ids"]} == {
        concept["id"] for concept in curriculum["concepts"]
    }


def test_required_fields_and_valid_curriculum_references() -> None:
    curriculum = _object(CURRICULUM.read_text())
    sections = {
        section["id"]: section["chapter_id"] for section in curriculum["sections"]
    }
    chapters = {
        concept["id"]: sections[concept["section_id"]]
        for concept in curriculum["concepts"]
    }
    for identifier, (question, key, _) in _join().items():
        assert set(question) == QUESTION_FIELDS
        assert set(key) == KEY_FIELDS
        assert re.fullmatch(r"REF-[a-z0-9-]+", identifier)
        assert re.fullmatch(r"F-[a-z0-9-]+", key["family_id"])
        assert question["language"] in {"en", "fr"}
        assert _nonempty(question["question"])
        assert key["partition"] in {"core", "challenge"}
        assert key["difficulty"] in {"introductory", "intermediate", "advanced"}
        for field in (
            "expected_model",
            "expected_answer",
            "mathematical_justification",
        ):
            assert _nonempty(key[field]), (identifier, field)
        assumptions = key["necessary_assumptions"]
        assert (
            isinstance(assumptions, list)
            and assumptions
            and all(_nonempty(item) for item in assumptions)
        )
        ids = key["concept_ids"]
        assert isinstance(ids, list) and len(ids) == len(set(ids))
        assert set(ids) <= chapters.keys()
        assert key["chapter"] == (chapters[ids[0]] if ids else None)
        if key["partition"] == "core":
            assert ids and key["category"] in CORE_CATEGORIES
            assert key["expected_behavior"] == "solve"
        else:
            assert key["expected_behavior"] == CHALLENGE_BEHAVIORS[key["category"]]
            assert bool(ids) == (key["category"] != "out_of_scope")


def test_all_numeric_answers_replay_and_other_answers_have_rubrics() -> None:
    for identifier, (_, key, _) in _join().items():
        verification = key["verification"]
        assert set(verification) == {"method", "expression"}
        expression = verification["expression"]
        exact, approximate = key["exact_result"], key["approximate_result"]
        tolerance = key["tolerance"]
        if expression is None:
            expected_method = (
                "analytical_argument"
                if key["partition"] == "core"
                else "premise_review"
            )
            assert verification["method"] == expected_method
            assert exact is approximate is tolerance is None
            continue
        assert verification["method"] == "independent_analytical_calculation"
        assert key["partition"] == "core"
        result = analytical_value(expression)
        if isinstance(result, Fraction):
            assert set(exact) == {"numerator", "denominator"}
            assert type(exact["numerator"]) is type(exact["denominator"]) is int
            assert exact["numerator"] == result.numerator, identifier
            assert exact["denominator"] == result.denominator, identifier
            assert approximate is tolerance is None
            assert Fraction(key["expected_answer"]) == result
        else:
            assert exact is None
            assert math.isfinite(approximate)
            assert set(tolerance) == {"absolute", "relative"}
            assert tolerance["absolute"] == 0
            assert 0 < tolerance["relative"] <= 5e-4
            assert float(key["expected_answer"]) == approximate
            assert math.isclose(approximate, result, rel_tol=1e-13), identifier


def test_independent_enumeration_and_integral_anchors() -> None:
    cases = _join()

    def exact(slug: str) -> Fraction:
        answer = cases[f"REF-{slug}"][1]["exact_result"]
        return Fraction(answer["numerator"], answer["denominator"])

    assert exact("palindrome") == sum(
        word == word[::-1] for word in product("ABCD", repeat=6)
    )
    assert exact("multiples-three") == Fraction(
        sum(any(n % d == 0 for d in (4, 6, 10)) for n in range(1, 61)), 60
    )
    assert exact("binomial-exact") == Fraction(
        sum(word.count("F") == 3 for word in product("SSF", repeat=5)), 3**5
    )
    subsets = list(combinations(range(10), 4))
    assert exact("hyper-zero-tail") == Fraction(
        sum(any(i < 3 for i in subset) for subset in subsets), len(subsets)
    )
    assert exact("density-piecewise") == Fraction(2 * 2, 1 + 2 * 2)

    # Midpoint integration of the Gaussian density, independent of erfc.
    width = 2 / 20_000
    integral = width * sum(
        math.exp(-((-1 + (i + 0.5) * width) ** 2) / 2) / math.sqrt(2 * math.pi)
        for i in range(20_000)
    )
    expected = cases["REF-normal-center-area"][1]["approximate_result"]
    assert integral == pytest.approx(expected, abs=2e-9)


def test_family_isolation_and_explicit_variants() -> None:
    rows = _join()
    family_split: dict[str, str] = {}
    for identifier, (question, key, split) in rows.items():
        assert family_split.setdefault(key["family_id"], split) == split, identifier
        parent = key["variant_of"]
        if parent is not None:
            original_question, original_key, original_split = rows[parent]
            assert original_split == split and original_key["variant_of"] is None
            assert key == {**original_key, "id": identifier, "variant_of": parent}
            assert _normalize(question["question"]) != _normalize(
                original_question["question"]
            )
    for split in SPLITS:
        subset = [(q, k) for q, k, s in rows.values() if s == split]
        assert {q["language"] for q, _ in subset} == {"en", "fr"}
        assert {k["chapter"] for _, k in subset if k["partition"] == "core"} == {
            "COMB",
            "PROB",
            "DISCRETE",
            "CONTINUOUS",
        }
        assert {k["category"] for _, k in subset if k["partition"] == "challenge"} == (
            CHALLENGE_BEHAVIORS.keys()
        )


def _similarity_form(text: str) -> str:
    # Mask numeric literals to help flag cosmetic parameter substitutions.
    return re.sub(r"\d+", "#", _normalize(text))


def _near_duplicate(left: str, right: str, threshold: float) -> bool:
    comparison = SequenceMatcher(None, left, right, autojunk=False)
    return comparison.quick_ratio() >= threshold and comparison.ratio() >= threshold


def test_duplicate_questions_and_cosmetic_variations() -> None:
    rows = _join()
    texts = {
        identifier: _normalize(question["question"])
        for identifier, (question, _, _) in rows.items()
    }
    assert len(set(texts.values())) == len(texts)
    masked = {identifier: _similarity_form(text) for identifier, text in texts.items()}
    for left, right in combinations(masked, 2):
        if rows[left][1]["family_id"] != rows[right][1]["family_id"]:
            assert not _near_duplicate(masked[left], masked[right], 0.90), (left, right)


def test_reference_data_is_isolated_from_runtime_evidence() -> None:
    knowledge = ROOT / "knowledge"
    prompts = ROOT / "src/alea/prompts"
    agent = ROOT / "src/alea/agent"
    assert not DATA.resolve().is_relative_to(knowledge.resolve())
    assert all(not path.is_symlink() for path in DATA.iterdir())
    files = [
        *knowledge.rglob("*.md"),
        *prompts.rglob("*.txt"),
        *agent.rglob("*.py"),
    ]
    evidence = [_normalize(path.read_text()) for path in files]
    package = ROOT / "src/alea"
    package_sources = package.rglob("*.py")
    for path in package_sources:
        if path.is_relative_to(package / "evaluation"):
            continue
        source = path.read_text()
        assert "reference-v1" not in source
        assert "alea.evaluation" not in source
        assert "keys-held-out.jsonl" not in source
        assert "keys-development.jsonl" not in source
    older_questions = [
        _similarity_form(row[field])
        for path in (ROOT / "data/evaluation").glob("*.jsonl")
        for row in _rows(path)
        for field in ("question", "query")
        if isinstance(row.get(field), str)
    ]
    for question, _, _ in _join().values():
        text = _normalize(question["question"])
        assert all(text not in document for document in evidence), question["id"]
        masked = _similarity_form(text)
        assert not any(
            _near_duplicate(masked, older, 0.90) for older in older_questions
        ), question["id"]
