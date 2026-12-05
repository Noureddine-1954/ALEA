"""Family-aware reliability estimates from independently reviewed answers."""

import json
from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import asdict, dataclass
from fractions import Fraction
from typing import Literal

from alea.agent import Answer
from alea.reasoning.probability import Beta, empirical_probability, expected_loss

Verification = Literal["calculation_checked", "unverified"]
DEFAULT_PRIOR = Beta(1, 1)


@dataclass(frozen=True)
class Evidence:
    """Facts available for a proposed answer before joining review labels."""

    verification: Verification
    repaired: bool

    @classmethod
    def from_answer(cls, answer: Answer) -> "Evidence | None":
        if answer.status != "solved":
            return None
        return cls(
            "unverified" if answer.direct else "calculation_checked",
            bool(answer.corrections),
        )


@dataclass(frozen=True)
class ReviewedAnswer:
    """Evaluator-only label for overall correctness of a proposed answer."""

    family: str
    evidence: Evidence
    correct: bool


@dataclass(frozen=True)
class Estimate:
    successes: int
    observations: int
    prior: Beta

    @property
    def frequency(self) -> Fraction:
        return empirical_probability(self.successes, self.observations)

    @property
    def posterior(self) -> Beta:
        return self.prior.posterior(self.successes, self.observations - self.successes)


@dataclass(frozen=True)
class Reliability:
    """Estimates by verification and repair status with explicit fit provenance."""

    strata: Mapping[Evidence, Estimate]
    provenance: str
    minimum_families: int

    @classmethod
    def fit(
        cls,
        reviews: Iterable[ReviewedAnswer],
        *,
        provenance: str,
        minimum_families: int,
        prior: Beta = DEFAULT_PRIOR,
    ) -> "Reliability":
        if not provenance.strip() or type(minimum_families) is not int:
            raise ValueError("Expected fit provenance and integer minimum family count")
        if minimum_families < 2:
            raise ValueError("Expected at least two distinct families per estimate")
        seen: set[str] = set()
        outcomes: dict[Evidence, list[bool]] = defaultdict(list)
        for review in reviews:
            if not review.family.strip() or review.family in seen:
                raise ValueError("Preselect one reviewed answer per distinct family")
            if type(review.correct) is not bool:
                raise TypeError("Expected an independently reviewed binary outcome")
            seen.add(review.family)
            outcomes[review.evidence].append(review.correct)
        return cls(
            {
                evidence: Estimate(sum(labels), len(labels), prior)
                for evidence, labels in outcomes.items()
                if len(labels) >= minimum_families
            },
            provenance,
            minimum_families,
        )


@dataclass(frozen=True)
class Decision:
    answer_loss: Fraction
    abstain_loss: Fraction
    recommended: Literal["answer", "abstain"]


def compare_losses(
    p_correct: Fraction, *, correct: Fraction, incorrect: Fraction, abstain: Fraction
) -> Decision:
    """Choose the lower expected loss, using abstention to break exact ties."""
    if correct > incorrect:
        raise ValueError("Incorrect-answer loss must be at least correct-answer loss")
    answer_loss = expected_loss(((p_correct, correct), (1 - p_correct, incorrect)))
    abstain_loss = expected_loss(((1, abstain),))
    return Decision(
        answer_loss, abstain_loss, "answer" if answer_loss < abstain_loss else "abstain"
    )


@dataclass(frozen=True)
class LossPolicy:
    correct: Fraction = Fraction(0)
    incorrect: Fraction = Fraction(4)
    abstain: Fraction = Fraction(1)

    def __post_init__(self) -> None:
        compare_losses(
            Fraction(1, 2),
            correct=self.correct,
            incorrect=self.incorrect,
            abstain=self.abstain,
        )


@dataclass(frozen=True)
class ReasoningRecord:
    """Version 1 observation record, independent of the solution schema."""

    schema_version: Literal["1.0"]
    method: Literal["beta_bernoulli"]
    evidence: Evidence | None
    provenance: str | None
    estimate: Estimate | None
    decision: Decision | None
    actual_action: str
    fallback: (
        Literal[
            "no_proposed_answer", "no_fit", "insufficient_families", "incompatible_fit"
        ]
        | None
    )

    def payload(self) -> dict[str, object]:
        """Serialize the evidence and mathematically derived estimates."""
        data: dict[str, object] = asdict(self)
        if self.estimate is not None:
            data["estimate"] = {
                **asdict(self.estimate),
                "empirical_frequency": self.estimate.frequency,
                "posterior": asdict(self.estimate.posterior),
                "posterior_mean": self.estimate.posterior.mean,
                "parameter_variance": self.estimate.posterior.variance,
            }
        return data

    def dumps(self) -> str:
        """Encode exact values as numerator and denominator pairs."""

        def encode(value: object) -> dict[str, int]:
            if not isinstance(value, Fraction):
                raise TypeError("Unsupported reasoning record value")
            return {"numerator": value.numerator, "denominator": value.denominator}

        return json.dumps(self.payload(), default=encode, allow_nan=False)


DEFAULT_LOSS_POLICY = LossPolicy()


def observe(
    answer: Answer,
    model: Reliability | None = None,
    *,
    policy: LossPolicy = DEFAULT_LOSS_POLICY,
) -> ReasoningRecord:
    """Record a recommendation after validation without changing the answer."""
    evidence = Evidence.from_answer(answer)
    estimate = model.strata.get(evidence) if model is not None and evidence else None
    decision = None
    fallback: (
        Literal[
            "no_proposed_answer", "no_fit", "insufficient_families", "incompatible_fit"
        ]
        | None
    )
    if evidence is None:
        fallback = "no_proposed_answer"
    elif model is None:
        fallback = "no_fit"
    elif estimate is None:
        fallback = "insufficient_families"
    else:
        fallback = None
        decision = compare_losses(
            estimate.posterior.mean,
            correct=policy.correct,
            incorrect=policy.incorrect,
            abstain=policy.abstain,
        )
    return ReasoningRecord(
        "1.0",
        "beta_bernoulli",
        evidence,
        model.provenance if model is not None else None,
        estimate,
        decision,
        "answer" if evidence is not None else answer.status,
        fallback,
    )
