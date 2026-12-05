"""Offline provenance and runtime compatibility of reviewed fits."""

import json
from dataclasses import replace
from fractions import Fraction
from pathlib import Path

import pytest

from alea.agent import solve
from alea.agent.provider import DEMO_QUESTIONS
from alea.config import load_settings
from alea.evaluation.fit_reliability import build_fit
from alea.evaluation.reference import load_reference
from alea.evaluation.review_packet import prepare_review
from alea.reasoning.artifact import read_fit, runtime_signature, sha256
from alea.reasoning.reliability import Evidence
from alea.settings import Backend, Language

ROOT = Path(__file__).resolve().parents[1]


def test_fit_joins_frozen_development_results_and_matches_live_runtime(
    tmp_path: Path,
) -> None:
    settings = load_settings(ROOT / "config/default.toml", environ={})
    solution = solve(DEMO_QUESTIONS["win"], settings).solution()
    settings = replace(
        settings, model=replace(settings.model, backend=Backend.LOCAL_LLAMA)
    )
    directory = settings.evaluation.dataset_dir / "reference-v1"
    development = load_reference(directory, "development")
    signature = runtime_signature(settings)
    predictions = []
    families = set()
    for q in development.questions:
        key = development.keys[q.id]
        row: dict[str, object] = {"id": q.id, "mode": "E", "repetition": 0}
        predictions.append(row)
        if (
            q.language == Language.FR
            and key.partition == "core"
            and key.variant_of is None
        ):
            families.add(key.family)
            synthetic = replace(
                solution, question=q.question, provider=str(settings.model.backend)
            )
            row.update(status="solved", solution=json.loads(synthetic.dumps()))
    run = {
        "manifest": {
            **signature,
            "dataset_sha256": development.fingerprint,
            "dataset": development.provenance,
            "split": "dev",
        },
        "predictions": predictions,
    }
    raw = json.dumps(run).encode()
    packet = prepare_review(directory, raw, language=Language.FR, seed=42)
    assert packet["selected_families"] == len(families)
    assert packet["reviewed_run_sha256"] == sha256(raw)
    entries = packet["entries"]
    assert isinstance(entries, list) and len(entries) == len(families)
    assert all(
        "correct" not in entry and entry["annotation"]["overall_correct"] is None
        for entry in entries
    )
    labels = "\n".join(
        json.dumps({**entry["annotation"], "overall_correct": True})
        for entry in entries
    ).encode()
    artifact = build_fit(
        directory,
        raw,
        labels,
        reviewed_run=sha256(raw),
        language=Language.FR,
        folds=5,
        seed=42,
        minimum_families=2,
    )
    path = tmp_path / "reviewed.json"
    path.write_text(json.dumps(artifact, default=str), encoding="utf-8")
    fitted = read_fit(path, settings, knowledge=solution.resources.corpus_hash)
    assert fitted.strata[Evidence("calculation_checked", False)].posterior.mean == (
        Fraction(len(families) + 1, len(families) + 2)
    )
    with pytest.raises(ValueError, match="does not match"):
        read_fit(path, settings, knowledge="different corpus")
    with pytest.raises(ValueError, match="fingerprint differs"):
        build_fit(
            directory,
            raw,
            labels,
            reviewed_run="0" * 64,
            language=Language.FR,
            folds=5,
            seed=42,
            minimum_families=2,
        )
    run["manifest"]["split"] = "test"  # type: ignore[index]
    heldout = json.dumps(run).encode()
    with pytest.raises(ValueError, match="development dataset"):
        build_fit(
            directory,
            heldout,
            labels,
            reviewed_run=sha256(heldout),
            language=Language.FR,
            folds=5,
            seed=42,
            minimum_families=2,
        )
