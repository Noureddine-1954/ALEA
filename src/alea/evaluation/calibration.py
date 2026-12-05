"""Out-of-fold calibration of independently reviewed development answers."""

import argparse
import json
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path
from typing import Literal

from alea.agent.plans import decode_json
from alea.config import load_settings
from alea.evaluation.reference import development_folds, load_reference
from alea.reasoning.probability import Beta, brier_score
from alea.reasoning.reliability import Evidence, Reliability, ReviewedAnswer


@dataclass(frozen=True)
class Review:
    question_id: str
    evidence: Evidence
    overall_correct: bool


@dataclass(frozen=True)
class CalibrationBin:
    lower: Fraction
    upper: Fraction
    observations: int
    mean_forecast: Fraction
    observed_rate: Fraction


@dataclass(frozen=True)
class CalibrationReport:
    development_fingerprint: str
    reviews: int
    scored: int
    brier: Fraction | None
    base_rate_brier: Fraction | None
    bins: tuple[CalibrationBin, ...]
    tested_strata: tuple[Evidence, ...]


def cross_validate(
    directory: Path,
    reviews: Sequence[Review],
    *,
    folds: int,
    seed: int,
    minimum_families: int,
    bins: int = 5,
) -> CalibrationReport:
    """Evaluate forecasts for distinct, preselected primary development families."""
    if type(bins) is not int or bins < 1:
        raise ValueError("Expected a positive integer bin count")
    development = load_reference(directory, "development")
    assignments = development_folds(directory, folds=folds, seed=seed)
    selected: dict[int, list[ReviewedAnswer]] = defaultdict(list)
    families: set[str] = set()
    for review in reviews:
        key = development.keys.get(review.question_id)
        if key is None or key.partition != "core" or key.variant_of is not None:
            raise ValueError("Review must identify a primary development question")
        if key.family in families:
            raise ValueError("Preselect one reviewed answer per family")
        if type(review.overall_correct) is not bool:
            raise TypeError("Expected reviewed binary overall correctness")
        families.add(key.family)
        selected[assignments[review.question_id]].append(
            ReviewedAnswer(key.family, review.evidence, review.overall_correct)
        )
    tested_strata: dict[Evidence, int] = defaultdict(int)
    forecasts: list[tuple[Fraction, bool]] = []
    baseline: list[tuple[Fraction, bool]] = []
    for fold, testing in selected.items():
        training = [
            row for index, rows in selected.items() if index != fold for row in rows
        ]
        model = Reliability.fit(
            training,
            provenance=f"{development.fingerprint}:fold-{fold}:seed-{seed}",
            minimum_families=minimum_families,
        )
        successes = sum(row.correct for row in training)
        base_rate = Beta(1, 1).posterior(successes, len(training) - successes).mean
        for row in testing:
            if estimate := model.strata.get(row.evidence):
                tested_strata[row.evidence] += 1
                forecasts.append((estimate.posterior.mean, row.correct))
                baseline.append((base_rate, row.correct))

    grouped: dict[int, list[tuple[Fraction, bool]]] = defaultdict(list)
    for estimate_value, observed in forecasts:
        grouped[min(bins - 1, int(estimate_value * bins))].append(
            (estimate_value, observed)
        )
    reliability_bins = tuple(
        CalibrationBin(
            Fraction(index, bins),
            Fraction(index + 1, bins),
            len(rows),
            sum((value for value, _ in rows), Fraction()) / len(rows),
            Fraction(sum(observed for _, observed in rows), len(rows)),
        )
        for index, rows in sorted(grouped.items())
    )
    return CalibrationReport(
        development.fingerprint,
        len(reviews),
        len(forecasts),
        brier_score(forecasts) if forecasts else None,
        brier_score(baseline) if baseline else None,
        reliability_bins,
        tuple(
            evidence
            for evidence, count in tested_strata.items()
            if count >= minimum_families
        ),
    )


def parse_reviews(text: str) -> list[Review]:
    """Read explicit independent overall-correctness annotations."""
    reviews = []
    for line in text.splitlines():
        row = decode_json(line)
        if not isinstance(row, dict) or set(row) != {
            "question_id",
            "verification",
            "repaired",
            "overall_correct",
        }:
            raise ValueError("Expected a review object with exactly four fields")
        identifier = row["question_id"]
        verification: Literal["calculation_checked", "unverified"]
        if row["verification"] == "calculation_checked":
            verification = "calculation_checked"
        elif row["verification"] == "unverified":
            verification = "unverified"
        else:
            raise ValueError("Unknown calculation verification category")
        if (
            not isinstance(identifier, str)
            or not identifier.strip()
            or type(row["repaired"]) is not bool
            or type(row["overall_correct"]) is not bool
        ):
            raise ValueError("Invalid reviewed answer fields")
        reviews.append(
            Review(
                identifier,
                Evidence(verification, row["repaired"]),
                row["overall_correct"],
            )
        )
    return reviews


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviews", type=Path)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--minimum-families", type=int, required=True)
    args = parser.parse_args()
    try:
        settings = load_settings(args.config)
        report = cross_validate(
            settings.evaluation.dataset_dir / "reference-v1",
            parse_reviews(args.reviews.read_text(encoding="utf-8")),
            folds=args.folds,
            seed=settings.evaluation.seed,
            minimum_families=args.minimum_families,
        )
    except (ValueError, OSError, KeyError) as error:
        parser.error(str(error))
    print(json.dumps(asdict(report), default=str, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
