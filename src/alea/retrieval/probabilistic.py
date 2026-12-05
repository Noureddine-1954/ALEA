"""One-vs-rest multinomial Bayes for multilabel concept ranking."""

import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from alea.reasoning.probability import normalize_log_weights
from alea.retrieval.vocabulary import Vocabulary

INTERVAL = re.compile(
    r"([\[\](])\s*[+-]?(?:\d+(?:\.\d+)?|∞)\s*[,;]\s*"
    r"[+-]?(?:\d+(?:\.\d+)?|∞)\s*([\[\])])"
)


def features(question: str, vocabulary: Vocabulary) -> Counter[str]:
    """Extract bilingual lexical features and mathematical notation."""
    normalized = unicodedata.normalize("NFKC", question)
    tokens = Counter(vocabulary.tokens(normalized))
    for left, right in INTERVAL.findall(normalized):
        tokens["@interval"] += 1
        tokens["@left_closed" if left == "[" else "@left_open"] += 1
        tokens["@right_closed" if right == "]" else "@right_open"] += 1
    for match in re.findall(r"(?<![<>])(?:>=|<=|[<>≤≥])", normalized):
        tokens["@strict" if match in ("<", ">") else "@inclusive"] += 1
    return tokens


@dataclass(frozen=True)
class BinaryModel:
    positive: Counter[str]
    negative: Counter[str]
    positives: int


@dataclass(frozen=True)
class ConceptRanker:
    vocabulary: Vocabulary
    terms: frozenset[str]
    models: Mapping[str, BinaryModel]
    documents: int

    @classmethod
    def fit(
        cls, vocabulary: Vocabulary, examples: Iterable[tuple[str, Iterable[str]]]
    ) -> "ConceptRanker":
        """Fit on labeled development questions selected by the caller."""
        aggregate: Counter[str] = Counter()
        positive: dict[str, Counter[str]] = {}
        counts: Counter[str] = Counter()
        documents = 0
        for question, labels in examples:
            document = features(question, vocabulary)
            aggregate.update(document)
            documents += 1
            for label in set(labels):
                positive.setdefault(label, Counter()).update(document)
                counts[label] += 1
        if not aggregate or documents < 2:
            raise ValueError("Ranking requires at least two documents and vocabulary")
        return cls(
            vocabulary,
            frozenset(aggregate),
            {
                label: BinaryModel(known, aggregate - known, counts[label])
                for label, known in positive.items()
                if counts[label] < documents
            },
            documents,
        )

    def scores(self, question: str) -> dict[str, float]:
        """Estimate marginal relevance under each independent binary model."""
        query = {
            term: count
            for term, count in features(question, self.vocabulary).items()
            if term in self.terms
        }
        if not query:
            return {}
        scores = {}
        for label, model in self.models.items():
            weights = []
            for count, terms in (
                (model.positives, model.positive),
                (self.documents - model.positives, model.negative),
            ):
                denominator = math.log(terms.total() + len(self.terms))
                weights.append(
                    math.log((count + 1) / (self.documents + 2))
                    + sum(
                        frequency * (math.log(terms[term] + 1) - denominator)
                        for term, frequency in query.items()
                    )
                )
            scores[label] = normalize_log_weights(weights)[0]
        return scores
