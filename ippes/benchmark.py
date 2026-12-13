"""Benchmark retrieval against the reference judgments."""
from __future__ import annotations

from ippes.case import Case
from ippes.metrics import mean, ranking_metrics
from ippes.retrieval import Retriever


def retrieval_benchmark(case: Case, retriever: Retriever, variants: dict[str, list[str]] | None = None) -> dict:
    """Score each bid-requirement query that has at least one relevant passage.

    variants maps a requirement id to reworded queries; each wording becomes its own query.
    """
    queries = []
    for bid in case.bids:
        index = retriever.index(bid)
        for requirement in case.rubric.requirements:
            relevant = set(case.judgment(bid.id, requirement.id).relevant)
            wordings = variants.get(requirement.id, []) if variants else [requirement.query]
            if not relevant:
                continue
            for wording in wordings:
                ranking = [h.passage.id for h in retriever.rank(index, requirement, wording)]
                queries.append({"bid": bid.id, "requirement": requirement.id, "query": wording,
                                "ranking": ranking, "relevant": sorted(relevant),
                                **ranking_metrics(ranking, relevant)})
    return {"method": retriever.name, "queries": queries, "mean": _means(queries)}


def _means(queries: list[dict]) -> dict[str, float]:
    if not queries:
        return {}
    names = [k for k, v in queries[0].items() if isinstance(v, float)]
    return {k: mean([q[k] for q in queries]) for k in names}
