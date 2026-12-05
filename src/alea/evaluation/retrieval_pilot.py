"""Measure matched BM25 context packing on frozen development questions."""

import argparse
import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from hashlib import sha256
from pathlib import Path
from statistics import fmean

from alea.config import load_settings
from alea.evaluation.dataset import Question
from alea.evaluation.figures import plot_rates
from alea.evaluation.pilot import linked_tools, select_pilot
from alea.evaluation.reference import load_reference
from alea.retrieval import retrieve
from alea.retrieval.corpus import load_corpus
from alea.settings import Settings


@dataclass(frozen=True)
class Observation:
    id: str
    chapter: str
    concept_ids: tuple[str, ...]
    concept_recall: float
    tool_recall: float | None
    context_units: int
    missing_concepts: tuple[str, ...]
    missing_tools: tuple[str, ...]


def _summary(rows: Sequence[Observation]) -> dict[str, int | float | None]:
    scores = [row.tool_recall for row in rows if row.tool_recall is not None]
    return {
        "questions": len(rows),
        "linked_tool_targets": len(scores),
        "concept_recall": fmean(row.concept_recall for row in rows) if rows else None,
        "linked_tool_recall": fmean(scores) if scores else None,
        "mean_context_units": fmean(row.context_units for row in rows)
        if rows
        else None,
    }


def measure(
    settings: Settings, *, full: bool, figure: Path | None = None
) -> dict[str, object]:
    dataset = load_reference(
        settings.evaluation.dataset_dir / "reference-v1", "development"
    )
    questions: Sequence[Question]
    selection: dict[str, object]
    if full:
        questions = [
            q
            for q in dataset.questions
            if dataset.keys[q.id].partition == "core"
            and dataset.keys[q.id].variant_of is None
        ]
        selection = {"method": "all-primary-development"}
    else:
        questions, selection = select_pilot(dataset, settings.evaluation.seed)
    reports: dict[str, object] = {}
    chart: dict[str, dict[str, object]] = {}
    for name, balanced in (("bm25", False), ("balanced_bm25", True)):
        rows = []
        for question in questions:
            context = retrieve(question.question, settings.rag, balanced=balanced)
            key = dataset.keys[question.id]
            concepts = set(key.concept_ids)
            tools = linked_tools(key.concept_ids)
            missed = concepts - {hit.concept.source_id for hit in context.hits}
            missed_tools = tools - {tool.id for tool in context.tools}
            rows.append(
                Observation(
                    question.id,
                    key.chapter,
                    key.concept_ids,
                    len(concepts - missed) / len(concepts),
                    len(tools - missed_tools) / len(tools) if tools else None,
                    context.context_units,
                    tuple(sorted(missed)),
                    tuple(sorted(missed_tools)),
                )
            )
        aggregate = _summary(rows)
        chart[name] = {
            "Concept recall": aggregate["concept_recall"],
            "Linked-tool recall": aggregate["linked_tool_recall"],
        }
        reports[name] = {
            "aggregate": aggregate,
            "by_chapter": {
                chapter: _summary([row for row in rows if row.chapter == chapter])
                for chapter in sorted({row.chapter for row in rows})
            },
            "observations": [asdict(row) for row in rows],
        }
    rag = settings.rag
    if figure is not None:
        plot_rates(figure, f"Development retrieval ({len(questions)} questions)", chart)
    return {
        "dataset_sha256": dataset.fingerprint,
        "corpus_sha256": load_corpus(rag.course_path)[0],
        "vocabulary_sha256": sha256(rag.vocabulary_path.read_bytes()).hexdigest(),
        "selection": selection,
        "retrieval": {
            k: v
            for k, v in asdict(rag).items()
            if k not in {"course_path", "vocabulary_path"}
        },
        "inference": False,
        "arms": reports,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--plot", type=Path)
    parser.add_argument("--set", action="append", nargs=2, default=[])
    args = parser.parse_args()
    try:
        settings = load_settings(profile=args.profile, overrides=dict(args.set))
        report = measure(settings, full=args.full, figure=args.plot)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
