"""Evaluator-only access to the frozen reference-v1 questions and rubrics."""

import hashlib
import math
import random
from dataclasses import dataclass, replace
from fractions import Fraction
from pathlib import Path
from typing import Literal

from alea.agent.plans import decode_json
from alea.evaluation.dataset import Question, _list, _text
from alea.evaluation.scoring import ExpectedStatus, number
from alea.settings import Language

DatasetName = Literal["legacy", "reference-v1"]
Split = Literal["development", "held-out"]
BEHAVIORS: dict[str, ExpectedStatus] = {
    "solve": "solved",
    "request_clarification": "needs_clarification",
    "identify_invalid_premise": "unsupported",
    "identify_out_of_scope": "unsupported",
}


@dataclass(frozen=True)
class ReferenceKey:
    family: str
    chapter: str
    concept_ids: tuple[str, ...]
    category: str
    difficulty: str
    model: str
    assumptions: tuple[str, ...]
    partition: str
    variant_of: str | None
    behavior: str
    answer: str
    justification: str
    verification_method: str
    exact: Fraction | None
    approximate: float | None
    tolerance: tuple[float, float] | None

    @property
    def status(self) -> ExpectedStatus:
        return BEHAVIORS[self.behavior]

    @property
    def exclusion(self) -> str | None:
        if self.partition == "challenge":
            return "challenge_rubric"
        if self.variant_of is not None:
            return "variant"
        if self.exact is None and self.approximate is None:
            return "mathematical_rubric"
        return None


@dataclass(frozen=True)
class ReferenceDataset:
    questions: list[Question]
    keys: dict[str, ReferenceKey]
    fingerprint: str
    provenance: dict[str, object]


def _object(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("Expected a reference dataset object")
    return value


def _finite(value: object) -> float:
    if isinstance(value, bool) or not isinstance(value, (float, int)):
        raise ValueError("Expected a finite reference number")
    if not math.isfinite(value):
        raise ValueError("Expected a finite reference number")
    return float(value)


def _key(row: dict[str, object]) -> ReferenceKey:
    behavior = _text(row["expected_behavior"])
    partition = _text(row["partition"])
    if (
        behavior not in BEHAVIORS
        or partition not in {"core", "challenge"}
        or (behavior == "solve") != (partition == "core")
    ):
        raise ValueError("Invalid reference behavior or partition")
    exact_value, approx_value = row["exact_result"], row["approximate_result"]
    exact = number(exact_value) if exact_value is not None else None
    approx = _finite(approx_value) if approx_value is not None else None
    tolerance = None
    if approx is not None:
        bounds = _object(row["tolerance"])
        tolerance = _finite(bounds["absolute"]), _finite(bounds["relative"])
        if min(tolerance) < 0 or max(tolerance) <= 0:
            raise ValueError("Invalid reference tolerance")
    elif row["tolerance"] is not None:
        raise ValueError("Tolerance requires an approximate result")
    if (exact is not None and approx is not None) or (
        partition == "challenge" and (exact is not None or approx is not None)
    ):
        raise ValueError("Conflicting reference results")
    verification = _object(row["verification"])
    method = _text(verification["method"])
    expected_method = (
        "independent_analytical_calculation"
        if exact is not None or approx is not None
        else "analytical_argument"
        if partition == "core"
        else "premise_review"
    )
    if method != expected_method:
        raise ValueError("Inconsistent reference verification method")
    return ReferenceKey(
        _text(row["family_id"]),
        _text(row["chapter"]) if row["chapter"] is not None else "unmapped",
        tuple(_text(item) for item in _list(row["concept_ids"])),
        _text(row["category"]),
        _text(row["difficulty"]),
        _text(row["expected_model"]),
        tuple(_text(item) for item in _list(row["necessary_assumptions"])),
        partition,
        _text(row["variant_of"]) if row["variant_of"] is not None else None,
        behavior,
        _text(row["expected_answer"]),
        _text(row["mathematical_justification"]),
        method,
        exact,
        approx,
        tolerance,
    )


def load_reference(directory: Path, split: Split) -> ReferenceDataset:
    """Verify and load only the requested split, keeping inputs and keys separate."""
    if split not in ("development", "held-out"):
        raise ValueError("Unknown reference split")
    raw = (directory / "manifest.json").read_bytes()
    manifest = _object(decode_json(raw.decode("utf-8")))
    if type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1:
        raise ValueError("Unsupported reference dataset schema")
    entries = _object(manifest["files"])
    hashes: dict[str, str] = {}

    def read(kind: str) -> dict[str, dict[str, object]]:
        name = f"{kind}-{split}.jsonl"
        data = (directory / name).read_bytes()
        entry = _object(entries[name])
        digest = hashlib.sha256(data).hexdigest()
        rows = data.decode("utf-8").splitlines()
        if not rows or digest != entry["sha256"] or len(rows) != entry["rows"]:
            raise ValueError(f"Reference manifest mismatch for {name}")
        hashes[name] = digest
        result: dict[str, dict[str, object]] = {}
        for line in rows:
            row = _object(decode_json(line))
            identifier = _text(row["id"])
            if identifier in result:
                raise ValueError(f"Duplicate reference ID in {name}")
            result[identifier] = row
        return result

    questions: list[Question] = []
    for identifier, row in read("questions").items():
        if set(row) != {"id", "language", "question"}:
            raise ValueError("Unexpected fields in a reference question")
        questions.append(
            Question(
                identifier, Language(_text(row["language"])), _text(row["question"])
            )
        )
    keys = {identifier: _key(row) for identifier, row in read("keys").items()}
    if {question.id for question in questions} != keys.keys():
        raise ValueError("Reference question and key IDs differ")
    if len({" ".join(q.question.casefold().split()) for q in questions}) != len(
        questions
    ):
        raise ValueError("Duplicate reference question")
    for key in keys.values():
        if key.variant_of is not None:
            parent = keys.get(key.variant_of)
            if (
                parent is None
                or parent != replace(key, partition="core", variant_of=None)
                or key.partition != "core"
            ):
                raise ValueError("Invalid reference variant parent")
    provenance: dict[str, object] = {
        "name": "reference-v1",
        "schema_version": 1,
        "dataset_version": _text(manifest["dataset_version"]),
        "curriculum_version": _text(manifest["curriculum_version"]),
        "curriculum_sha256": _text(manifest["curriculum_sha256"]),
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "file_sha256": hashes,
        "verification": "provisional",
        "source": _text(manifest["source"]),
    }
    # Fixed-size hashes make this combination unambiguous.
    fingerprint = hashlib.sha256("".join(hashes.values()).encode("ascii")).hexdigest()
    return ReferenceDataset(questions, keys, fingerprint, provenance)


def development_folds(directory: Path, *, folds: int, seed: int) -> dict[str, int]:
    """Assign development IDs to seeded, family-grouped cross-validation folds."""
    dataset = load_reference(directory, "development")
    families = sorted({key.family for key in dataset.keys.values()})
    if type(folds) is not int or not 2 <= folds <= len(families):
        raise ValueError("Expected between two folds and the development family count")
    random.Random(seed).shuffle(families)
    assignments = {family: index % folds for index, family in enumerate(families)}
    return {
        identifier: assignments[key.family] for identifier, key in dataset.keys.items()
    }


def check_reference_split(
    development: ReferenceDataset, held_out: ReferenceDataset
) -> None:
    """Reject shared families, IDs and normalized questions."""
    if {key.family for key in development.keys.values()} & {
        key.family for key in held_out.keys.values()
    }:
        raise ValueError("Reference families overlap across splits")
    if development.keys.keys() & held_out.keys.keys():
        raise ValueError("Reference IDs overlap across splits")
    if {" ".join(q.question.casefold().split()) for q in development.questions} & {
        " ".join(q.question.casefold().split()) for q in held_out.questions
    }:
        raise ValueError("Reference questions overlap across splits")
