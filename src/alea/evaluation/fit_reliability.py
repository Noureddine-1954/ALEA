"""Build a reliability fit from a completed, independently reviewed dev run."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from alea.config import load_settings
from alea.evaluation.calibration import cross_validate, parse_reviews
from alea.evaluation.review_packet import development_run, verified_proposal
from alea.reasoning.artifact import RUNTIME_FIELDS, digest_field, sha256
from alea.reasoning.reliability import Reliability, ReviewedAnswer
from alea.settings import Language


def build_fit(
    directory: Path,
    result_bytes: bytes,
    review_bytes: bytes,
    *,
    reviewed_run: str,
    language: Language,
    folds: int,
    seed: int,
    minimum_families: int,
) -> dict[str, object]:
    """Join manual labels to exact mode E proposals; reject held-out evidence."""
    if digest_field(reviewed_run) != sha256(result_bytes):
        raise ValueError("Reviewed run fingerprint differs from the supplied results")
    development, metadata, rows = development_run(directory, result_bytes)
    runtime = {field: metadata[field] for field in RUNTIME_FIELDS}
    for name, value in runtime.items():
        if name.endswith("_sha256"):
            digest_field(value)
    expected_questions = {question.id: question for question in development.questions}

    reviews = parse_reviews(review_bytes.decode("utf-8"))
    for review in reviews:
        question = expected_questions.get(review.question_id)
        if question is None or question.id not in rows or question.language != language:
            raise ValueError("Review language or development question mismatch")
        packet = verified_proposal(rows[question.id], question, metadata)
        if (
            packet.verification != review.evidence.verification
            or bool(packet.warnings) != review.evidence.repaired
        ):
            raise ValueError("Review does not match a verified-policy mode E proposal")

    coverage = cross_validate(
        directory, reviews, folds=folds, seed=seed, minimum_families=minimum_families
    )
    if not coverage.tested_strata:
        raise ValueError("No reviewed answers meet out-of-fold support requirements")
    model_fit = Reliability.fit(
        (
            ReviewedAnswer(
                development.keys[review.question_id].family,
                review.evidence,
                review.overall_correct,
            )
            for review in reviews
        ),
        provenance=reviewed_run,
        minimum_families=minimum_families,
    )
    return {
        "schema": "alea-reliability-1",
        "language": language,
        "runtime": runtime,
        "development_sha256": development.fingerprint,
        "run_sha256": reviewed_run,
        "reviews_sha256": sha256(review_bytes),
        "minimum_families": minimum_families,
        "validation": {**asdict(coverage), "folds": folds, "seed": seed},
        "strata": [
            {
                "evidence": asdict(key),
                "successes": value.successes,
                "observations": value.observations,
            }
            for key, value in model_fit.strata.items()
            if key in coverage.tested_strata
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("reviews", type=Path)
    parser.add_argument("--reviewed-run-sha256", required=True)
    parser.add_argument(
        "--language", choices=list(Language), required=True, type=Language
    )
    parser.add_argument("--minimum-families", type=int, required=True)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--config", type=Path)
    args = parser.parse_args()
    try:
        settings = load_settings(args.config)
        fit = build_fit(
            settings.evaluation.dataset_dir / "reference-v1",
            args.results.read_bytes(),
            args.reviews.read_bytes(),
            reviewed_run=args.reviewed_run_sha256,
            language=args.language,
            folds=args.folds,
            seed=settings.evaluation.seed,
            minimum_families=args.minimum_families,
        )
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(fit, default=str, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
