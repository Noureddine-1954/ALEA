"""Offline, source-grounded concept and tool retrieval."""

import json
import math
import re
from collections import Counter
from dataclasses import asdict, dataclass
from inspect import formatannotation

from alea.registry import TOOL_REGISTRY, Tool
from alea.retrieval.corpus import Concept, load_corpus
from alea.retrieval.vocabulary import Vocabulary
from alea.settings import RetrievalSettings


def _tools(source_id: str) -> list[Tool]:
    return sorted(
        (t for t in TOOL_REGISTRY.values() if source_id in t.source_ids),
        key=lambda t: t.id,
    )


def coverage(settings: RetrievalSettings) -> dict[str, tuple[str, ...]]:
    """Map every ingested concept to its implemented tools, including empty rows."""
    _, concepts = load_corpus(settings.course_path)
    return {c.source_id: tuple(t.id for t in _tools(c.source_id)) for c in concepts}


@dataclass(frozen=True)
class Hit:
    concept: Concept
    score: float


@dataclass(frozen=True)
class Candidate:
    id: str
    version: int
    source_ids: tuple[str, ...]
    parameters: dict[str, str]
    returns: str
    applicability: str

    @classmethod
    def from_tool(cls, tool: Tool) -> "Candidate":
        return cls(
            tool.id,
            tool.version,
            tool.source_ids,
            {
                k: formatannotation(p.annotation)
                for k, p in tool.parameter_schema.items()
            },
            formatannotation(tool.return_type),
            tool.applicability,
        )


@dataclass(frozen=True)
class RetrievalResult:
    status: str
    corpus_fingerprint: str
    hits: tuple[Hit, ...]
    tools: tuple[Candidate, ...]
    context_units: int


def _units(hit: Hit | Candidate) -> int:
    """Count words and individual punctuation marks in each compact JSON record."""
    encoded = json.dumps(asdict(hit), ensure_ascii=False, separators=(",", ":"))
    return len(re.findall(r"\w+|[^\w\s]", encoded))


def _document(concept: Concept, vocabulary: Vocabulary) -> Counter[str]:
    body = [
        line
        for line in concept.excerpt.splitlines()
        if not line.startswith(("- Source:", "- Verification:", "- Related:"))
    ]
    metadata = [f"{t.id} {t.description}" for t in _tools(concept.source_id)]
    return Counter(vocabulary.tokens(" ".join([concept.title, *body, *metadata])))


def retrieve(question: str, settings: RetrievalSettings) -> RetrievalResult:
    """Rank an up-to-date corpus and pack complete records into a bounded context."""
    fingerprint, concepts = load_corpus(settings.course_path)
    vocabulary = Vocabulary(settings.vocabulary_path)
    terms = sorted(set(vocabulary.tokens(question)))
    documents = [_document(concept, vocabulary) for concept in concepts]
    lengths = [doc.total() for doc in documents]
    average = sum(lengths) / len(documents) or 1.0
    weights = {}
    for term in terms:
        frequency = sum(term in doc for doc in documents)
        weights[term] = math.log1p(
            (len(documents) - frequency + 0.5) / (frequency + 0.5)
        )
    ranked = []
    for concept, doc, length in zip(concepts, documents, lengths, strict=True):
        norm = settings.bm25_k1 * (
            1 - settings.bm25_b + settings.bm25_b * length / average
        )
        score = sum(
            weights[t] * doc[t] * (settings.bm25_k1 + 1) / (doc[t] + norm)
            for t in terms
            if t in doc
        )
        if score > 0 and score >= settings.min_score:
            ranked.append(Hit(concept, score))
    ranked.sort(key=lambda hit: (-hit.score, hit.concept.source_id))

    hits: list[Hit] = []
    candidates: dict[str, Candidate] = {}
    units = 0
    for hit in ranked[: settings.top_k]:
        cost = _units(hit)
        if units + cost > settings.context_token_budget:
            continue
        hits.append(hit)
        units += cost
        for tool in _tools(hit.concept.source_id):
            if tool.id in candidates or len(candidates) >= settings.max_candidate_tools:
                continue
            candidate = Candidate.from_tool(tool)
            cost = _units(candidate)
            if units + cost <= settings.context_token_budget:
                candidates[tool.id] = candidate
                units += cost
    status = "matched" if hits else "context_limit" if ranked else "no_match"
    if not question.strip():
        status = "empty_query"
    return RetrievalResult(
        status, fingerprint, tuple(hits), tuple(candidates.values()), units
    )
