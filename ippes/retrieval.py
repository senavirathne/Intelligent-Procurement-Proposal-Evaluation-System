"""Rank the passages of one bid against one requirement."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ippes.bm25 import BM25
from ippes.case import Bid, Passage, Requirement, Rubric
from ippes.text import normalize


@dataclass(frozen=True)
class Hit:
    passage: Passage
    score: float
    signals: dict[str, float] = field(default_factory=dict)


class ConceptMatcher:
    """Counts how many labels of each requirement concept a text mentions."""

    def __init__(self, labels: dict[str, list[str]]):
        self.requirement_ids = list(labels)
        self.labels = [[normalize(label) for label in labels[r]] for r in self.requirement_ids]

    @classmethod
    def from_rubric(cls, rubric: Rubric) -> ConceptMatcher:
        return cls({r.id: list(r.aliases) for r in rubric.requirements})

    def position(self, requirement_id: str) -> int:
        return self.requirement_ids.index(requirement_id)

    def counts(self, normalized_text: str) -> list[int]:
        return [sum(label in normalized_text for label in labels) for labels in self.labels]


class BidIndex:
    """Searchable view of one bid. Every signal is computed within the bid, so evidence never crosses bids."""

    def __init__(self, bid: Bid, concepts: ConceptMatcher):
        self.bid = bid
        self.concepts = concepts
        self.normalized = [normalize(p.text) for p in bid.passages]
        self.bm25 = BM25([p.text for p in bid.passages])
        self.concept_counts = [concepts.counts(text) for text in self.normalized]

    def lexical(self, query: str) -> list[float]:
        """BM25 scaled so the best passage in this bid scores 1."""
        raw = self.bm25.scores(query)
        top = max(raw, default=0.0) or 1.0
        return [s / top for s in raw]

    def concept(self, requirement_id: str) -> list[float]:
        """Cosine between each passage's concept counts and the requirement's own concept."""
        position = self.concepts.position(requirement_id)
        return [_cosine_with_axis(counts, position) for counts in self.concept_counts]

    def anchored(self, requirement_id: str) -> list[bool]:
        """Whether each passage mentions at least one label of the requirement's concept."""
        position = self.concepts.position(requirement_id)
        return [counts[position] > 0 for counts in self.concept_counts]


METHODS = ("bm25", "bm25+concept")


def rank(index: BidIndex, requirement: Requirement, method: str = "bm25") -> list[Hit]:
    signals = {"bm25": index.lexical(requirement.query)}
    if method == "bm25":
        fused = signals["bm25"]
    elif method == "bm25+concept":
        signals["concept"] = index.concept(requirement.id)
        fused = [0.55 * b + 0.45 * c for b, c in zip(signals["bm25"], signals["concept"])]
    else:
        raise ValueError(f"Unknown retrieval method {method!r}; choose one of {METHODS}")
    return _sorted_hits(index.bid.passages, fused, signals)


def _sorted_hits(passages, fused, signals) -> list[Hit]:
    hits = [
        Hit(passage=p, score=fused[i], signals={name: values[i] for name, values in signals.items()})
        for i, p in enumerate(passages)
    ]
    return sorted(hits, key=lambda h: (-h.score, h.passage.page, h.passage.id))


def _cosine_with_axis(vector: list[int], axis: int) -> float:
    norm = math.hypot(*vector)
    return vector[axis] / norm if norm else 0.0
