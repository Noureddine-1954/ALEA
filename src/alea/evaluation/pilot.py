"""Select the predeclared development pilot independently of solver outcomes."""

from hashlib import sha256

from alea.evaluation.dataset import Question
from alea.evaluation.reference import ReferenceDataset
from alea.registry import TOOL_REGISTRY

PILOT = "chapter-family-v1"
CHAPTERS = ("COMB", "PROB", "DISCRETE", "CONTINUOUS")


def primary_questions(dataset: ReferenceDataset) -> list[Question]:
    return [
        question
        for question in dataset.questions
        if (key := dataset.keys[question.id]).partition == "core"
        and key.variant_of is None
    ]


def select_primary(
    dataset: ReferenceDataset,
) -> tuple[list[Question], dict[str, object]]:
    questions = primary_questions(dataset)
    return questions, {
        "method": "all-primary-v1",
        "question_ids": [q.id for q in questions],
    }


def linked_tools(concept_ids: tuple[str, ...]) -> set[str]:
    """Return the metadata-linked retrieval targets for evaluator use."""
    targets = set(concept_ids)
    return {t.id for t in TOOL_REGISTRY.values() if targets.intersection(t.source_ids)}


def select_pilot(
    dataset: ReferenceDataset, seed: int
) -> tuple[list[Question], dict[str, object]]:
    def priority(kind: str, identifier: str) -> bytes:
        return sha256(f"{PILOT}:{seed}:{kind}:{identifier}".encode()).digest()

    selected: list[Question] = []
    families: set[str] = set()
    for chapter in CHAPTERS:
        representatives: dict[str, Question] = {}
        for question in sorted(
            dataset.questions, key=lambda q: (priority("question", q.id), q.id)
        ):
            key = dataset.keys[question.id]
            if (
                key.chapter == chapter
                and key.partition == "core"
                and key.variant_of is None
                and key.family not in families
            ):
                representatives.setdefault(key.family, question)
        chosen = sorted(
            representatives, key=lambda family: (priority("family", family), family)
        )[:6]
        if len(chosen) != 6:
            raise ValueError(f"The pilot requires six distinct families in {chapter}")
        selected.extend(representatives[family] for family in chosen)
        families.update(chosen)
    return selected, {
        "method": PILOT,
        "seed": seed,
        "questions_per_chapter": 6,
        "question_ids": [q.id for q in selected],
    }


def select_operational(
    dataset: ReferenceDataset, seed: int
) -> tuple[list[Question], dict[str, object]]:
    """Take one root per chapter and one additional multi-step root."""
    roots, _ = select_pilot(dataset, seed)
    selected = roots[::6]
    composed = next(
        (
            q
            for q in roots
            if q not in selected and dataset.keys[q.id].category == "multi_step"
        ),
        None,
    )
    if composed is None:
        raise ValueError("Operational pilot requires an additional multi-step root")
    selected.append(composed)
    return selected, {
        "method": "operational-five-v1",
        "seed": seed,
        "question_ids": [q.id for q in selected],
    }
