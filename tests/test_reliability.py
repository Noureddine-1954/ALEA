"""Reliability and loss checks with explicitly synthetic review observations."""

from fractions import Fraction

import pytest

from alea.reasoning.reliability import (
    Evidence,
    Reliability,
    ReviewedAnswer,
    compare_losses,
)


def test_family_threshold_and_loss_ties() -> None:
    evidence = Evidence("calculation_checked", False)
    reviews = [
        ReviewedAnswer("f1", evidence, True),
        ReviewedAnswer("f2", evidence, False),
    ]
    model = Reliability.fit(reviews, provenance="unit test", minimum_families=2)
    estimate = model.strata[evidence]
    assert estimate.frequency == estimate.posterior.mean == Fraction(1, 2)
    assert estimate.posterior.variance == Fraction(1, 20)
    assert Evidence("unverified", True) not in model.strata
    assert not Reliability.fit(
        reviews, provenance="unit test", minimum_families=3
    ).strata
    with pytest.raises(ValueError, match="distinct family"):
        Reliability.fit(reviews + reviews, provenance="unit test", minimum_families=2)
    losses = {"correct": Fraction(0), "incorrect": Fraction(4), "abstain": Fraction(1)}
    tie = compare_losses(Fraction(3, 4), **losses)
    assert tie.answer_loss == tie.abstain_loss == 1
    assert tie.recommended == "abstain"
    assert compare_losses(Fraction(4, 5), **losses).recommended == "answer"


def test_observation_preserves_validation_and_actual_action() -> None:
    from alea.agent import Answer
    from alea.reasoning.reliability import observe

    answer = Answer("solved", "mock", "Synthetic exercise")
    insufficient = observe(answer)
    assert insufficient.fallback == "no_fit"
    assert insufficient.estimate is None
    evidence = Evidence("calculation_checked", False)
    model = Reliability.fit(
        [ReviewedAnswer("f1", evidence, False), ReviewedAnswer("f2", evidence, False)],
        provenance="synthetic unit test",
        minimum_families=2,
    )
    record = observe(answer, model)
    assert record.decision is not None
    assert record.decision.recommended == "abstain"
    assert record.actual_action == "answer"
    assert answer.status == "solved"
    assert record.payload()["schema_version"] == "1.0"
    failure = observe(
        Answer("backend_unavailable", "mock", "Synthetic exercise"), model
    )
    assert failure.estimate is None
    assert failure.fallback == "no_proposed_answer"
    assert failure.actual_action == "backend_unavailable"


def test_cli_reasoning_is_opt_in(capsys: pytest.CaptureFixture[str]) -> None:
    import json

    from alea.cli import main

    args = ["solve", "--profile", "mock", "--demo", "win", "--format", "json"]
    assert main(args) == 0
    off = json.loads(capsys.readouterr().out)
    assert "reasoning" not in off
    assert main([*args, "--set", "reasoning.observe", "true"]) == 0
    on = json.loads(capsys.readouterr().out)
    assert on["solution"] == off["solution"]
    assert on["reasoning"]["fallback"] == "no_fit"
    assert on["reasoning"]["estimate"] is None
    assert on["reasoning"]["actual_action"] == "answer"


def test_calibration_uses_only_held_back_development_families() -> None:
    from pathlib import Path

    from alea.evaluation.calibration import Review, cross_validate
    from alea.evaluation.reference import load_reference

    directory = Path(__file__).resolve().parents[1] / "data/evaluation/reference-v1"
    dataset = load_reference(directory, "development")
    evidence = Evidence("calculation_checked", False)
    roots: dict[str, str] = {}
    for identifier, key in dataset.keys.items():
        if key.partition == "core" and key.variant_of is None:
            roots.setdefault(key.family, identifier)
    reviews = [Review(identifier, evidence, True) for identifier in roots.values()]
    report = cross_validate(directory, reviews, folds=5, seed=42, minimum_families=2)
    assert report.scored == report.reviews == len(roots)
    assert report.brier == report.base_rate_brier
    assert report.brier is not None and 0 < report.brier < Fraction(1, 100)
    assert sum(bucket.observations for bucket in report.bins) == len(roots)
    assert all(bucket.observed_rate == 1 for bucket in report.bins)
    assert report.replay_mean_loss == report.always_answer_mean_loss == 0
    negative = cross_validate(
        directory,
        [Review(review.question_id, evidence, False) for review in reviews],
        folds=5,
        seed=42,
        minimum_families=2,
    )
    assert negative.policy_abstentions == len(reviews)
    assert negative.replay_mean_loss == 1
    assert negative.always_answer_mean_loss == 4
    empty = cross_validate(directory, reviews[:1], folds=5, seed=42, minimum_families=2)
    assert empty.scored == 0 and empty.brier is None
    assert empty.replay_mean_loss == empty.always_answer_mean_loss == 0
    with pytest.raises(ValueError, match="primary development"):
        cross_validate(
            directory,
            [Review("unknown", evidence, False)],
            folds=5,
            seed=42,
            minimum_families=2,
        )
