"""Select the predeclared development pilot independently of solver outcomes."""

from hashlib import sha256

from alea.evaluation.dataset import Question
from alea.evaluation.reference import ReferenceDataset
from alea.registry import TOOL_REGISTRY

PILOT = "chapter-family-v1"
CHAPTERS = ("COMB", "PROB", "DISCRETE", "CONTINUOUS")


def linked_tools(concept_ids: tuple[str, ...]) -> set[str]:
    """Return the metadata-linked retrieval targets for evaluator use."""
    targets = set(concept_ids)
    return {t.id for t in TOOL_REGISTRY.values() if targets.intersection(t.source_ids)}


def select_pilot(
    dataset: ReferenceDataset, seed: int
) -> tuple[list[Question], dict[str, object]]:
    def priority(kind: str, identifier: str) -> bytes:
        return sha256(f"{PILOT}:{seed}:{kind}:{identifier}".encode()).digest()

    selected = []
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
