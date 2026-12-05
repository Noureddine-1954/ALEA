"""Paired offline ranking comparison on reference development families."""

import hashlib
import json
from collections import defaultdict
from pathlib import Path
from statistics import fmean
from time import perf_counter

from alea.config import load_settings
from alea.evaluation.reference import development_folds, load_reference
from alea.registry import TOOL_REGISTRY
from alea.retrieval import retrieve
from alea.retrieval.probabilistic import ConceptRanker
from alea.retrieval.vocabulary import Vocabulary
from alea.settings import RetrievalSettings


def _quality(actual: list[str], expected: set[str], limit: int) -> tuple[float, ...]:
    count = 0
    precision_sum = 0.0
    for rank, identifier in enumerate(actual, start=1):
        if identifier in expected:
            count += 1
            precision_sum += count / rank
    return (
        count / len(expected),
        count / len(actual) if actual else 0,
        precision_sum / min(len(expected), limit),
        float(bool(actual)),
    )


def compare_rankers(
    directory: Path, settings: RetrievalSettings, *, folds: int, seed: int
) -> dict[str, object]:
    dataset = load_reference(directory, "development")
    assignment = development_folds(directory, folds=folds, seed=seed)
    roots = [
        q
        for q in dataset.questions
        if dataset.keys[q.id].partition == "core"
        and dataset.keys[q.id].variant_of is None
    ]
    vocabulary = Vocabulary(settings.vocabulary_path)
    results: dict[str, dict[str, list[float]]] = {
        name: defaultdict(list)
        for name in ("bm25", "naive_bayes", "naive_bayes_with_bm25_head")
    }
    fold_counts = []
    for fold in range(folds):
        training = [q for q in roots if assignment[q.id] != fold]
        testing = [q for q in roots if assignment[q.id] == fold]
        model = ConceptRanker.fit(
            vocabulary, ((q.question, dataset.keys[q.id].concept_ids) for q in training)
        )
        fold_counts.append(
            {
                "fold": fold,
                "training": len(training),
                "testing": len(testing),
                "test_families": len({dataset.keys[q.id].family for q in testing}),
                "targets_without_model": sum(
                    len(set(dataset.keys[q.id].concept_ids) - model.models.keys())
                    for q in testing
                ),
            }
        )
        for question in testing:
            targets = set(dataset.keys[question.id].concept_ids)
            proxy_tools = {
                tool.id
                for tool in TOOL_REGISTRY.values()
                if targets.intersection(tool.source_ids)
            }
            # Alternate arm order to limit systematic timing bias.
            arms = [
                ("bm25", None),
                ("naive_bayes", model),
                ("naive_bayes_with_bm25_head", model),
            ]
            if assignment[question.id] % 2:
                arms.reverse()
            for name, ranker in arms:
                start = perf_counter()
                result = retrieve(
                    question.question,
                    settings,
                    ranker=ranker,
                    preserve_bm25_head=name == "naive_bayes_with_bm25_head",
                )
                metrics = results[name]
                metrics["seconds"].append(perf_counter() - start)
                metrics["context_units"].append(result.context_units)
                for prefix, ids, expected, limit in (
                    (
                        "concept",
                        [h.concept.source_id for h in result.hits],
                        targets,
                        settings.top_k,
                    ),
                    (
                        "tool_proxy",
                        [t.id for t in result.tools],
                        proxy_tools,
                        settings.max_candidate_tools,
                    ),
                ):
                    if expected:
                        for metric, value in zip(
                            ("recall", "precision", "average_precision", "coverage"),
                            _quality(ids, expected, limit),
                            strict=True,
                        ):
                            metrics[f"{prefix}_{metric}"].append(value)
    return {
        "dataset_sha256": dataset.fingerprint,
        "assignment_sha256": hashlib.sha256(
            json.dumps(assignment, sort_keys=True).encode()
        ).hexdigest(),
        "seed": seed,
        "folds": fold_counts,
        "queries": len(roots),
        "top_k": settings.top_k,
        "max_candidate_tools": settings.max_candidate_tools,
        "context_token_budget": settings.context_token_budget,
        "arms": {
            name: {
                key: {"mean": fmean(values), "n": len(values)}
                for key, values in metrics.items()
            }
            for name, metrics in results.items()
        },
    }


if __name__ == "__main__":
    settings = load_settings()
    print(
        json.dumps(
            compare_rankers(
                settings.evaluation.dataset_dir / "reference-v1",
                settings.rag,
                folds=5,
                seed=settings.evaluation.seed,
            ),
            indent=2,
        )
    )
