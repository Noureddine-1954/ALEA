"""Export ranking counts fitted on frozen primary development exercises."""

import json
from pathlib import Path

from alea.config import load_settings
from alea.evaluation.reference import load_reference
from alea.retrieval.fit import signature
from alea.retrieval.probabilistic import ConceptRanker
from alea.retrieval.vocabulary import Vocabulary


def build_ranker(directory: Path, vocabulary_path: Path) -> dict[str, object]:
    dataset = load_reference(directory, "development")
    model = ConceptRanker.fit(
        Vocabulary(vocabulary_path),
        (
            (question.question, key.concept_ids)
            for question in dataset.questions
            if (key := dataset.keys[question.id]).partition == "core"
            and key.variant_of is None
        ),
    )
    return {
        "schema": "alea-ranking-1",
        "signature": signature(vocabulary_path),
        "training_split": "development-primary",
        "dataset_sha256": dataset.fingerprint,
        "documents": model.documents,
        "terms": sorted(model.terms),
        "models": {
            label: {
                "positive": binary.positive,
                "negative": binary.negative,
                "positives": binary.positives,
            }
            for label, binary in sorted(model.models.items())
        },
    }


if __name__ == "__main__":
    settings = load_settings()
    print(
        json.dumps(
            build_ranker(
                settings.evaluation.dataset_dir / "reference-v1",
                settings.rag.vocabulary_path,
            ),
            ensure_ascii=False,
            sort_keys=True,
        )
    )
