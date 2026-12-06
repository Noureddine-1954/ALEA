"""Portable observation-only reliability fits with runtime compatibility checks."""

import hashlib
from dataclasses import asdict, replace
from fractions import Fraction
from pathlib import Path

from alea.agent import Answer
from alea.agent.http_provider import prompt_name
from alea.agent.plans import decode_json
from alea.reasoning.reliability import (
    DEFAULT_PRIOR,
    Estimate,
    Evidence,
    LossPolicy,
    ReasoningRecord,
    Reliability,
    observe,
)
from alea.retrieval.corpus import load_corpus
from alea.settings import Backend, Settings

RUNTIME_FIELDS = (
    "code_sha256",
    "knowledge_sha256",
    "vocabulary_sha256",
    "plan_prompt_sha256",
    "model",
    "endpoint_sha256",
    "agent",
    "math",
    "retrieval",
)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def code_fingerprint() -> str:
    root = Path(__file__).resolve().parents[1]
    digest = hashlib.sha256()
    for path in sorted([*root.rglob("*.py"), *root.rglob("*.txt")]):
        for value in (path.relative_to(root).as_posix().encode(), path.read_bytes()):
            digest.update(len(value).to_bytes(8, "big"))
            digest.update(value)
    return digest.hexdigest()


def runtime_signature(
    settings: Settings, *, knowledge: str | None = None
) -> dict[str, object]:
    """Fingerprint the full-resource verified evaluation policy and inputs."""
    config = asdict(settings.model)
    for key in ("base_url", "api_key_env", "artifact", "prompt_path"):
        config.pop(key)
    prompt = (
        Path(settings.model.prompt_path)
        if settings.model.prompt_path
        else Path(__file__).resolve().parents[1]
        / "prompts"
        / prompt_name(settings.model)
    )
    return {
        "code_sha256": code_fingerprint(),
        "knowledge_sha256": (
            load_corpus(settings.rag.course_path)[0] if knowledge is None else knowledge
        ),
        "vocabulary_sha256": sha256(settings.rag.vocabulary_path.read_bytes()),
        "plan_prompt_sha256": sha256(prompt.read_bytes()),
        "model": config,
        "endpoint_sha256": sha256(settings.model.base_url.encode()),
        "agent": asdict(settings.agent),
        "math": asdict(settings.math),
        "retrieval": {
            k: v for k, v in asdict(settings.rag).items() if not isinstance(v, Path)
        },
    }


def object_fields(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        raise ValueError("Expected a reliability data object")
    return value


def digest_field(value: object) -> str:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(char not in "0123456789abcdef" for char in value)
    ):
        raise ValueError("Expected a SHA-256 fingerprint")
    return value


def read_fit(path: Path, settings: Settings, *, knowledge: str) -> Reliability:
    """Load a fit only if its scope matches the actual run."""
    payload = object_fields(decode_json(path.read_text(encoding="utf-8")))
    if payload.get("schema") != "alea-reliability-1" or payload.get("language") != (
        settings.app.language
    ):
        raise ValueError("Reliability fit schema or language mismatch")
    if payload.get("runtime") != runtime_signature(settings, knowledge=knowledge):
        raise ValueError("Reliability fit does not match this runtime")
    provenance = ":".join(
        digest_field(payload.get(field))
        for field in ("development_sha256", "run_sha256", "reviews_sha256")
    )
    minimum = payload.get("minimum_families")
    rows = payload.get("strata")
    if (
        type(minimum) is not int
        or not 2 <= minimum <= 100000
        or not isinstance(rows, list)
    ):
        raise ValueError("Invalid reliability support")
    strata: dict[Evidence, Estimate] = {}
    for item in rows:
        row = object_fields(item)
        evidence = object_fields(row.get("evidence"))
        repaired = evidence.get("repaired")
        successes, observations = row.get("successes"), row.get("observations")
        if (
            type(repaired) is not bool
            or type(successes) is not int
            or type(observations) is not int
            or not 0 <= successes <= observations <= 100000
            or observations < minimum
        ):
            raise ValueError("Invalid reliability stratum")
        category = evidence.get("verification")
        if category not in ("calculation_checked", "unverified"):
            raise ValueError("Invalid verification category")
        key = Evidence(category, repaired)
        if key in strata:
            raise ValueError("Duplicate reliability stratum")
        strata[key] = Estimate(successes, observations, DEFAULT_PRIOR)
    return Reliability(strata, provenance, minimum)


def observe_configured(
    answer: Answer, settings: Settings, *, full_resources: bool
) -> ReasoningRecord:
    reasoning = settings.reasoning
    losses = LossPolicy(
        Fraction(reasoning.correct_loss),
        Fraction(reasoning.incorrect_loss),
        Fraction(reasoning.abstain_loss),
    )
    record = observe(answer, policy=losses)
    if not reasoning.observe or not reasoning.fit_path or answer.status != "solved":
        return record
    try:
        if (
            not full_resources
            or answer.outcomes
            or reasoning.ranking_fit_path
            or settings.model.backend == Backend.MOCK
        ):
            raise ValueError("Fit requires a real full-resource verified policy")
        fit = read_fit(Path(reasoning.fit_path), settings, knowledge=answer.fingerprint)
        return observe(answer, fit, policy=losses)
    except (OSError, ValueError, RecursionError):
        return replace(record, fallback="incompatible_fit")
