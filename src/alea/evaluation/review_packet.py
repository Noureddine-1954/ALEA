"""Prepare a blinded manual review packet from a completed development run."""

import argparse
import json
from collections import Counter
from pathlib import Path

from alea.agent.plans import decode_json
from alea.config import load_settings
from alea.evaluation.dataset import Question
from alea.evaluation.pilot import select_pilot, select_primary
from alea.evaluation.reference import ReferenceDataset, load_reference
from alea.reasoning.artifact import object_fields, sha256
from alea.settings import Backend, Language
from alea.solution import Solution


def development_run(
    directory: Path, result_bytes: bytes
) -> tuple[ReferenceDataset, dict[str, object], dict[str, dict[str, object]]]:
    """Load the frozen development release and check mode E completeness."""
    development = load_reference(directory, "development")
    run = object_fields(decode_json(result_bytes.decode("utf-8")))
    metadata = object_fields(run.get("manifest"))
    model = object_fields(metadata.get("model"))
    if (
        metadata.get("split") != "dev"
        or metadata.get("dataset_sha256") != development.fingerprint
        or metadata.get("dataset") != development.provenance
        or model.get("backend") not in {Backend.LOCAL_LLAMA, Backend.OPENAI_COMPATIBLE}
    ):
        raise ValueError("Expected a real reference development dataset run")
    rows = run.get("predictions")
    if not isinstance(rows, list):
        raise ValueError("Expected completed development predictions")
    predictions: dict[str, dict[str, object]] = {}
    for item in rows:
        row = object_fields(item)
        if row.get("mode") == "E" and row.get("repetition") == 0:
            identifier = row.get("id")
            if not isinstance(identifier, str) or identifier in predictions:
                raise ValueError("Invalid or duplicate prediction ID")
            predictions[identifier] = row
    expected = set(development.keys)
    if (selection := metadata.get("selection")) is not None:
        recorded = object_fields(selection)
        if recorded.get("method") == "all-primary-v1":
            questions, actual = select_primary(development)
        else:
            seed = metadata.get("evaluation_seed")
            if type(seed) is not int:
                raise ValueError("Expected a recorded development selection seed")
            questions, actual = select_pilot(development, seed)
        if recorded != actual:
            raise ValueError(
                "Calibration requires the frozen paired pilot or primary scope"
            )
        expected = {question.id for question in questions}
    if predictions.keys() != expected:
        raise ValueError("Expected one completed mode E prediction for every question")

    return development, metadata, predictions


def verified_proposal(
    row: dict[str, object], question: Question, metadata: dict[str, object]
) -> Solution:
    """Bind a solved proposal to its declared model, corpus and question."""
    model = object_fields(metadata.get("model"))
    solution = Solution.loads(json.dumps(row.get("solution")))
    if (
        row.get("status") != "solved"
        or solution.execution_status != "solved"
        or solution.question != question.question
        or solution.language != question.language
        or solution.resources.policy != "verified"
        or not solution.resources.knowledge_enabled
        or solution.resources.corpus_hash != metadata.get("knowledge_sha256")
        or solution.provider != model.get("backend")
        or solution.model_id != model.get("id")
        or solution.verification not in {"calculation_checked", "unverified"}
    ):
        raise ValueError("Prediction is not the expected verified mode E proposal")
    return solution


def prepare_review(
    directory: Path, result_bytes: bytes, *, language: Language, seed: int
) -> dict[str, object]:
    """Select one primary question per family before looking at outcomes."""
    development, metadata, predictions = development_run(directory, result_bytes)
    candidates = sorted(
        (
            item
            for item in development.questions
            if item.id in predictions
            and item.language == language
            and (key := development.keys[item.id]).partition == "core"
            and key.variant_of is None
        ),
        key=lambda item: sha256(f"{seed}:{item.id}".encode()),
    )
    seen: set[str] = set()
    excluded: Counter[str] = Counter()
    entries = []
    for question in candidates:
        key = development.keys[question.id]
        if key.family in seen:
            continue
        seen.add(key.family)
        row = predictions[question.id]
        if row.get("status") != "solved":
            excluded[str(row.get("status"))] += 1
            continue
        solution = verified_proposal(row, question, metadata)
        entries.append(
            {
                "question": question.question,
                "reference": {
                    "model": key.model,
                    "answer": key.answer,
                    "justification": key.justification,
                    "assumptions": key.assumptions,
                },
                "proposal": json.loads(solution.dumps()),
                "annotation": {
                    "question_id": question.id,
                    "verification": solution.verification,
                    "repaired": bool(solution.warnings),
                    "overall_correct": None,
                },
            }
        )
    return {
        "schema": "alea-review-packet-1",
        "reviewed_run_sha256": sha256(result_bytes),
        "development_sha256": development.fingerprint,
        "language": language,
        "selection_seed": seed,
        "selected_families": len(seen),
        "excluded": dict(excluded),
        "entries": entries,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument(
        "--language", type=Language, choices=list(Language), required=True
    )
    args = parser.parse_args()
    try:
        settings = load_settings(args.config)
        packet = prepare_review(
            settings.evaluation.dataset_dir / "reference-v1",
            args.results.read_bytes(),
            language=args.language,
            seed=settings.evaluation.seed,
        )
    except (OSError, ValueError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(packet, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
