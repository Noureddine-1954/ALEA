"""Offline, source-grounded concept and tool retrieval."""

import hashlib
import json
import math
import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from inspect import formatannotation
from itertools import zip_longest

from alea.registry import TOOL_REGISTRY, Tool
from alea.retrieval.corpus import Concept, load_corpus
from alea.retrieval.probabilistic import ConceptRanker
from alea.retrieval.vocabulary import Vocabulary
from alea.settings import RetrievalSettings


def _tools(source_id: str, registry: Mapping[str, Tool] = TOOL_REGISTRY) -> list[Tool]:
    return sorted(
        (t for t in registry.values() if source_id in t.source_ids),
        key=lambda t: t.id,
    )


def coverage(
    settings: RetrievalSettings, registry: Mapping[str, Tool] = TOOL_REGISTRY
) -> dict[str, tuple[str, ...]]:
    """Map every ingested concept to its implemented tools, including empty rows."""
    _, concepts = load_corpus(settings.course_path)
    return {
        c.source_id: tuple(t.id for t in _tools(c.source_id, registry))
        for c in concepts
    }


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
    def from_tool(
        cls, tool: Tool, sources: tuple[str, ...] | None = None
    ) -> "Candidate":
        return cls(
            tool.id,
            tool.version,
            tuple(
                source
                for source in tool.source_ids
                if sources is None or source in sources
            ),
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
    available_concepts: int | None = None


def evidence(context: RetrievalResult) -> list[dict[str, str]]:
    return [
        {
            "id": hit.concept.source_id,
            "title": hit.concept.title,
            "verification": hit.concept.verification,
            "excerpt": hit.concept.excerpt,
        }
        for hit in context.hits
    ]


def _units(hit: Hit | Candidate) -> int:
    """Count words and individual punctuation marks in each compact JSON record."""
    encoded = json.dumps(asdict(hit), ensure_ascii=False, separators=(",", ":"))
    return len(re.findall(r"\w+|[^\w\s]", encoded))


def _document(concept: Concept, vocabulary: Vocabulary) -> Counter[str]:
    body = [
        line
        for line in concept.excerpt.splitlines()
        if not line.startswith(
            ("- Source:", "- Verification:", "- Related:", "- Document:", "- Page:")
        )
    ]
    return Counter(vocabulary.tokens(" ".join(body)))


def retrieve(
    question: str,
    settings: RetrievalSettings,
    *,
    tool_metadata_only: bool = False,
    registry: Mapping[str, Tool] = TOOL_REGISTRY,
    include_knowledge: bool = True,
    excluded_sources: tuple[str, ...] = (),
    ranker: ConceptRanker | None = None,
    preserve_bm25_head: bool = False,
    balanced: bool = False,
) -> RetrievalResult:
    """Rank an up-to-date corpus and pack complete records into a bounded context."""
    if include_knowledge and not tool_metadata_only:
        fingerprint, concepts = load_corpus(settings.course_path)
    else:
        fingerprint, concepts = hashlib.sha256(b"").hexdigest(), []
    concepts = [c for c in concepts if c.source_id not in excluded_sources]
    if not include_knowledge or tool_metadata_only:
        concepts = []
    vocabulary = Vocabulary(settings.vocabulary_path)
    query = set(vocabulary.tokens(question))
    # Letter-arrangement questions often express multiplicity through a word.
    if {"letters", "words"} <= query and any(
        len(set(word.casefold())) < len(word)
        for word in re.findall(r"\b[^\W\d_]{3,}\b", question)
        if word.isupper() or f'"{word}"' in question or f"«{word}»" in question
    ):
        query.add("multiset")
    terms = sorted(query)
    documents = [_document(concept, vocabulary) for concept in concepts]
    headings = [set(vocabulary.tokens(concept.title)) for concept in concepts]
    for title, document in zip(headings, documents, strict=True):
        document.update(title)
    lengths = [doc.total() for doc in documents]
    average = sum(lengths) / len(documents) if lengths else 1.0
    weights = {}
    for term in terms:
        frequency = sum(term in doc for doc in documents)
        weights[term] = math.log1p(
            (len(documents) - frequency + 0.5) / (frequency + 0.5)
        )
    ranked = []
    for concept, doc, length, title in zip(
        concepts, documents, lengths, headings, strict=True
    ):
        norm = settings.bm25_k1 * (
            1 - settings.bm25_b + settings.bm25_b * length / average
        )
        score = sum(
            weights[t] * doc[t] * (settings.bm25_k1 + 1) / (doc[t] + norm)
            for t in terms
            if t in doc
        )
        if settings.bm25_k1:
            heading_score = sum(weights[t] for t in terms if t in title)
            # A one-word query should prefer general definitions over unasked
            # specializations, e.g. plain variance over normal variance.
            specificity = math.sqrt(1 + len(title - query)) if len(query) == 1 else 1
            score += settings.title_weight * heading_score / specificity
        if score > 0 and score >= settings.min_score:
            if concept.verification == "verified":
                score *= 1 + settings.verified_boost
            ranked.append(Hit(concept, score))
    ranked.sort(key=lambda hit: (-hit.score, hit.concept.source_id))

    relevance = ranker.scores(question) if ranker is not None and terms else {}
    if relevance:
        baseline_head = ranked[:1] if preserve_bm25_head else []
        by_id = {concept.source_id: concept for concept in concepts}
        ranked = [
            Hit(by_id[label], score)
            for label, score in sorted(
                relevance.items(), key=lambda pair: (-pair[1], pair[0])
            )
            if label in by_id
        ] + [hit for hit in ranked if hit.concept.source_id not in relevance]
        if baseline_head:
            first = baseline_head[0].concept.source_id
            ranked = baseline_head + [
                hit for hit in ranked if hit.concept.source_id != first
            ]

    hits: list[Hit] = []
    candidates: dict[str, Candidate] = {}
    units = 0
    tool_documents = [
        (
            tool,
            Counter(
                vocabulary.tokens(
                    " ".join(
                        (
                            tool.id,
                            tool.description,
                            tool.formula,
                            tool.applicability,
                        )
                    )
                )
            ),
        )
        for tool in registry.values()
    ]
    average_tool_length = (
        sum(doc.total() for _, doc in tool_documents) / len(tool_documents)
        if tool_documents
        else 1.0
    ) or 1.0
    tool_weights = {}
    for term in terms:
        frequency = sum(term in doc for _, doc in tool_documents)
        tool_weights[term] = math.log1p(
            (len(tool_documents) - frequency + 0.5) / (frequency + 0.5)
        )
    tool_rows: list[tuple[float, Tool]] = []
    for tool, document in tool_documents:
        norm = settings.bm25_k1 * (
            1
            - settings.bm25_b
            + settings.bm25_b * document.total() / average_tool_length
        )
        overlap = sum(
            tool_weights[term]
            * document[term]
            * (settings.bm25_k1 + 1)
            / (document[term] + norm)
            for term in terms
            if term in document
        )
        source_score = max(
            (hit.score for hit in ranked if hit.concept.source_id in tool.source_ids),
            default=0.0,
        )
        note_boost = 0.5 * source_score / (source_score + 10) if source_score else 0.0
        score = float(overlap) + note_boost
        if score > 0:
            tool_rows.append((score, tool))
    tool_rows.sort(key=lambda row: (-row[0], row[1].id))
    if relevance:
        baseline_tool_head = tool_rows[:1] if preserve_bm25_head else []
        # Maximum linked concept relevance is a ranking proxy, not a tool posterior.
        fallback = dict((tool.id, score) for score, tool in tool_rows)
        tool_rows = sorted(
            (
                (
                    max(
                        (
                            relevance[source]
                            for source in tool.source_ids
                            if source in relevance and source not in excluded_sources
                        ),
                        default=-1.0,
                    ),
                    tool,
                )
                for tool in registry.values()
            ),
            key=lambda row: (-row[0], -fallback.get(row[1].id, 0.0), row[1].id),
        )
        tool_rows = [row for row in tool_rows if row[0] >= 0 or row[1].id in fallback]
        if baseline_tool_head:
            first_tool = baseline_tool_head[0][1].id
            tool_rows = baseline_tool_head + [
                row for row in tool_rows if row[1].id != first_tool
            ]
    # A compound sample can need arithmetic whose names never occur in the
    # question. Reserve its building blocks before filling remaining slots.
    simultaneous_sample = re.search(
        r"\b(?:tir\w*|draw\w*|sampl\w*)\b[^.!?\n]{0,70}"
        r"\b(?:simultanément|simultaneously)\b",
        question,
        re.IGNORECASE,
    )
    if "ordered" not in query and ("replaceno" in query or simultaneous_sample):
        counting_tools = (
            "combination",
            "count_product",
            "uniform_probability",
            "subtract",
            "divide",
            "conditional_probability",
        )
        tool_rows = [
            (0.0, registry[name]) for name in counting_tools if name in registry
        ] + [row for row in tool_rows if row[1].id not in counting_tools]
    tool_context_limited = False
    note_pool = ranked[: settings.top_k]
    tool_pool = [tool for _, tool in tool_rows[: settings.max_candidate_tools]]
    if balanced:
        packing = [
            record
            for pair in zip_longest(tool_pool, note_pool)
            for record in pair
            if record is not None
        ]
    else:
        packing = [*note_pool, *tool_pool]
    for record in packing:
        item = (
            record
            if isinstance(record, Hit)
            else Candidate.from_tool(
                record, tuple(h.concept.source_id for h in hits) if not balanced else ()
            )
        )
        cost = _units(item)
        # Reserve the cost of all potential note links before selecting later notes.
        if balanced and isinstance(record, Tool):
            cost = _units(
                Candidate.from_tool(
                    record, tuple(h.concept.source_id for h in note_pool)
                )
            )
        if units + cost <= settings.context_token_budget:
            if isinstance(item, Hit):
                hits.append(item)
            else:
                candidates[item.id] = item
            units += cost
        elif isinstance(item, Candidate):
            tool_context_limited = True
    if balanced:
        sources = tuple(h.concept.source_id for h in hits)
        candidates = {
            identifier: Candidate.from_tool(registry[identifier], sources)
            for identifier in candidates
        }
        units = sum(_units(hit) for hit in hits) + sum(
            _units(candidate) for candidate in candidates.values()
        )
    status = (
        "matched"
        if hits
        else "context_limit"
        if ranked or tool_context_limited
        else "no_match"
    )
    if not question.strip():
        status = "empty_query"
    return RetrievalResult(
        status,
        fingerprint,
        tuple(hits),
        tuple(candidates.values()),
        units,
        len(concepts),
    )
