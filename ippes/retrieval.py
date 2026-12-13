"""Rank the passages of one bid against one requirement."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from ippes.bm25 import BM25
from ippes.case import Bid, Passage, Requirement
from ippes.models import Reranker
from ippes.ontology import ConceptMatcher, Ontology
from ippes.text import normalize
from ippes.vectorstore import VectorStore


@dataclass(frozen=True)
class Hit:
    passage: Passage
    score: float
    signals: dict[str, float | None] = field(default_factory=dict)


@dataclass(frozen=True)
class Method:
    lexical: str | None = "bm25"  # "bm25", "expanded" (ontology labels added) or None
    dense: bool = False
    concept: bool = False
    rerank: bool = False


# The deployed pipeline: BM25 with ontology expansion and dense search, fused by RRF. Cross-encoder
# re-ranking helped on the rubric's wording but hurt on reworded queries, so it stays optional.
PIPELINE = "hybrid+expansion"

# Each step of the ablation adds one component. "bm25+concept" is the previous JavaScript hybrid.
METHODS = {
    "bm25": Method(),
    "bm25+concept": Method(concept=True),
    "bm25+expansion": Method(lexical="expanded"),
    "dense": Method(lexical=None, dense=True),
    "hybrid": Method(dense=True),
    "hybrid+expansion": Method(lexical="expanded", dense=True),
    "hybrid+expansion+rerank": Method(lexical="expanded", dense=True, rerank=True),
}


class BidIndex:
    """Lexical and concept signals for one bid. Signals are computed within the bid, so evidence never crosses bids."""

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


class Retriever:
    def __init__(self, ontology: Ontology, method: str = "bm25", store: VectorStore | None = None,
                 reranker: Reranker | None = None, rerank_depth: int = 10, dense_depth: int = 10):
        if method not in METHODS:
            raise ValueError(f"Unknown retrieval method {method!r}; choose one of {list(METHODS)}")
        self.name, self.method = method, METHODS[method]
        if self.method.dense and store is None:
            raise ValueError(f"{method} needs a vector store")
        if self.method.rerank and reranker is None:
            raise ValueError(f"{method} needs a reranker")
        self.ontology, self.store, self.reranker = ontology, store, reranker
        self.rerank_depth, self.dense_depth = rerank_depth, dense_depth
        self.concepts = ontology.concept_matcher()

    def index(self, bid: Bid) -> BidIndex:
        if self.method.dense:
            self.store.add(bid)
        return BidIndex(bid, self.concepts)

    def lexical_query(self, requirement: Requirement, query: str | None = None) -> str:
        query = query or requirement.query
        if self.method.lexical == "expanded":
            return f"{query} {self.ontology.expansion(requirement.id)}"
        return query

    def rank(self, index: BidIndex, requirement: Requirement, query: str | None = None) -> list[Hit]:
        """Order the bid's passages for a requirement. A query replaces the requirement's own wording."""
        query = query or requirement.query
        signals = {}
        if self.method.lexical:
            signals["bm25"] = index.lexical(self.lexical_query(requirement, query))
        if self.method.dense:
            nearest = self.store.search(index.bid.id, query, self.dense_depth)
            signals["dense"] = [nearest.get(p.id) for p in index.bid.passages]
        if self.method.concept:
            signals["concept"] = index.concept(requirement.id)
        hits = _sorted_hits(index.bid.passages, self._fuse(signals), signals)
        return self._rerank(query, hits) if self.method.rerank else hits

    def search(self, index: BidIndex, query: str, k: int = 4) -> list[Hit]:
        """Free-text search within one bid: BM25, plus dense search and re-ranking when configured."""
        signals = {"bm25": index.lexical(query)}
        if self.method.dense:
            nearest = self.store.search(index.bid.id, query, self.dense_depth)
            signals["dense"] = [nearest.get(p.id) for p in index.bid.passages]
        fused = signals["bm25"] if len(signals) == 1 else reciprocal_rank_fusion(list(signals.values()))
        hits = _sorted_hits(index.bid.passages, fused, signals)
        hits = self._rerank(query, hits) if self.method.rerank else hits
        return hits[:k]

    def _fuse(self, signals: dict[str, list[float | None]]) -> list[float]:
        if len(signals) == 1:
            return [-1.0 if v is None else v for v in next(iter(signals.values()))]
        if self.method.concept:
            return [0.55 * b + 0.45 * c for b, c in zip(signals["bm25"], signals["concept"])]
        return reciprocal_rank_fusion(list(signals.values()))

    def _rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        top, rest = hits[:self.rerank_depth], hits[self.rerank_depth:]
        scores = self.reranker.scores(query, [h.passage.text for h in top])
        rescored = [Hit(h.passage, h.score, {**h.signals, "rerank": s}) for h, s in zip(top, scores)]
        order = sorted(range(len(top)), key=lambda i: -scores[i])
        return [rescored[i] for i in order] + rest


def reciprocal_rank_fusion(signal_lists: list[list[float | None]], k: int = 60) -> list[float]:
    """Sum of 1 / (k + rank) across signals. Ties take the earlier position; None means not retrieved."""
    fused = [0.0] * len(signal_lists[0])
    for values in signal_lists:
        retrieved = [i for i, v in enumerate(values) if v is not None]
        order = sorted(retrieved, key=lambda i: (-values[i], i))
        for rank, i in enumerate(order, start=1):
            fused[i] += 1 / (k + rank)
    return fused


def _sorted_hits(passages, fused, signals) -> list[Hit]:
    hits = [
        Hit(passage=p, score=fused[i], signals={name: values[i] for name, values in signals.items()})
        for i, p in enumerate(passages)
    ]
    return sorted(hits, key=lambda h: (-h.score, h.passage.page, h.passage.id))


def _cosine_with_axis(vector: list[int], axis: int) -> float:
    norm = math.hypot(*vector)
    return vector[axis] / norm if norm else 0.0
