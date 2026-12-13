"""Benchmark retrieval and assessment against the reference judgments."""
from __future__ import annotations

from ippes.case import Case
from ippes.metrics import mean, ranking_metrics
from ippes.retrieval import BidIndex, ConceptMatcher, rank


def retrieval_benchmark(case: Case, method: str, concepts: ConceptMatcher | None = None) -> dict:
    """Score each bid-requirement query that has at least one relevant passage."""
    concepts = concepts or ConceptMatcher.from_rubric(case.rubric)
    queries = []
    for bid in case.bids:
        index = BidIndex(bid, concepts)
        for requirement in case.rubric.requirements:
            relevant = set(case.judgment(bid.id, requirement.id).relevant)
            if not relevant:
                continue
            ranking = [h.passage.id for h in rank(index, requirement, method)]
            queries.append({"bid": bid.id, "requirement": requirement.id, "ranking": ranking,
                            "relevant": sorted(relevant), **ranking_metrics(ranking, relevant)})
    names = [k for k in queries[0] if k not in ("bid", "requirement", "ranking", "relevant")]
    return {"method": method, "queries": queries, "mean": {k: mean([q[k] for q in queries]) for k in names}}
