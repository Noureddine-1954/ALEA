"""Measure macro source recall over the annotated retrieval development split."""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from alea.config import load_settings
from alea.retrieval import coverage, retrieve
from alea.settings import RetrievalSettings


@dataclass(frozen=True)
class Evaluation:
    queries: int
    k: int
    recall_at_k: float
    missed_sources: dict[str, list[str]]


def evaluate(path: Path, settings: RetrievalSettings) -> Evaluation:
    known = coverage(settings)
    recalls = []
    misses = {}
    seen = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        identifier = row["id"]
        expected = set(row["sources"])
        if identifier in seen or not expected or expected.difference(known):
            raise ValueError(f"Invalid annotations for {identifier}")
        seen.add(identifier)
        result = retrieve(row["question"], settings)
        returned = {hit.concept.source_id for hit in result.hits}
        recalls.append(len(expected & returned) / len(expected))
        if expected - returned:
            misses[identifier] = sorted(expected - returned)
    if not recalls:
        raise ValueError("Empty evaluation dataset")
    return Evaluation(len(recalls), settings.top_k, sum(recalls) / len(recalls), misses)


if __name__ == "__main__":
    settings = load_settings()
    report = evaluate(
        settings.evaluation.dataset_dir / "retrieval-dev.jsonl", settings.rag
    )
    print(json.dumps(asdict(report), ensure_ascii=False))
