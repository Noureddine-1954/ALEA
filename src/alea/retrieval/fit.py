"""Read frozen experimental ranking parameters without evaluation data."""

import hashlib
import re
from collections import Counter
from pathlib import Path

from alea.retrieval import probabilistic
from alea.retrieval.probabilistic import BinaryModel, ConceptRanker
from alea.retrieval.vocabulary import Vocabulary

MAX_ARTIFACT_BYTES = 4_000_000


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def signature(path: Path) -> dict[str, str]:
    return {
        "features_sha256": _digest(Path(probabilistic.__file__).read_bytes()),
        "vocabulary_code_sha256": _digest(
            Path(__file__).with_name("vocabulary.py").read_bytes()
        ),
        "vocabulary_sha256": _digest(path.read_bytes()),
    }


def _counts(value: object, terms: frozenset[str]) -> Counter[str]:
    if not isinstance(value, dict) or any(
        key not in terms or type(count) is not int or not 0 < count <= 1_000_000
        for key, count in value.items()
    ):
        raise ValueError("Invalid ranking term counts")
    return Counter(value)


def read_ranker(path: Path, vocabulary_path: Path) -> ConceptRanker:
    """Validate the artifact before exposing it to the ranker."""
    from alea.agent.plans import decode_json

    with path.open("rb") as stream:
        data = stream.read(MAX_ARTIFACT_BYTES + 1)
    if len(data) > MAX_ARTIFACT_BYTES:
        raise ValueError("Ranking artifact exceeds size limit")
    value = decode_json(data.decode("utf-8"))
    if (
        not isinstance(value, dict)
        or value.get("schema") != "alea-ranking-1"
        or value.get("training_split") != "development-primary"
        or value.get("signature") != signature(vocabulary_path)
        or not isinstance(value.get("dataset_sha256"), str)
        or not re.fullmatch(r"[0-9a-f]{64}", value["dataset_sha256"])
    ):
        raise ValueError("Ranking artifact is incompatible")
    documents, terms, models = (
        value.get(key) for key in ("documents", "terms", "models")
    )
    if (
        type(documents) is not int
        or not 2 <= documents <= 100_000
        or not isinstance(terms, list)
        or not terms
        or any(not isinstance(term, str) or not 0 < len(term) <= 256 for term in terms)
        or not isinstance(models, dict)
        or not models
        or len(models) > 1000
    ):
        raise ValueError("Invalid ranking parameters")
    universe: frozenset[str] = frozenset(terms)
    if len(universe) != len(terms):
        raise ValueError("Duplicate ranking features")
    binary = {}
    total: Counter[str] | None = None
    for label, row in models.items():
        if not isinstance(row, dict) or not re.fullmatch(r"[A-Z0-9-]{1,100}", label):
            raise ValueError("Invalid ranking class")
        positives = row.get("positives")
        if type(positives) is not int or not 0 < positives < documents:
            raise ValueError("Invalid ranking class support")
        positive, negative = (
            _counts(row.get(key), universe) for key in ("positive", "negative")
        )
        aggregate = positive + negative
        if aggregate.keys() != universe or (total is not None and aggregate != total):
            raise ValueError("Inconsistent ranking class totals")
        total = aggregate
        binary[label] = BinaryModel(positive, negative, positives)
    return ConceptRanker(Vocabulary(vocabulary_path), universe, binary, documents)
