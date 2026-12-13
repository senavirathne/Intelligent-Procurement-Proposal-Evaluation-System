import pytest

from ippes.benchmark import retrieval_benchmark
from ippes.case import load_case
from ippes.retrieval import BidIndex, ConceptMatcher, rank

CASE = load_case()
CONCEPTS = ConceptMatcher.from_rubric(CASE.rubric)


def test_hits_come_only_from_the_searched_bid():
    index = BidIndex(CASE.bid("palmyra"), CONCEPTS)

    hits = rank(index, CASE.rubric.requirement("C2"), "bm25")

    assert len(hits) == 18
    assert {h.passage.bid_id for h in hits} == {"palmyra"}


def test_bm25_finds_the_bid_guarantee_passage_first():
    index = BidIndex(CASE.bid("saffron"), CONCEPTS)

    hits = rank(index, CASE.rubric.requirement("C2"), "bm25")

    assert hits[0].passage.id == "p5b"
    assert hits[0].signals["bm25"] == 1.0


def test_concept_signal_counts_alias_mentions():
    counts = CONCEPTS.counts("the bid guarantee is a bank draft from our bank")

    assert counts[CONCEPTS.position("C2")] == 2


@pytest.mark.parametrize("method", ["bm25", "bm25+concept"])
def test_lexical_methods_reproduce_the_javascript_benchmark(method):
    # evaluation/results.json from the JavaScript harness reported these means for both methods.
    mean = retrieval_benchmark(CASE, method)["mean"]

    assert round(mean["P@3"], 4) == 0.3444
    assert round(mean["R@3"], 4) == 0.95
    assert round(mean["MAP"], 4) == 0.9605
    assert round(mean["nDCG@3"], 4) == 0.9616


def test_benchmark_skips_queries_without_relevant_passages():
    result = retrieval_benchmark(CASE, "bm25")

    assert len(result["queries"]) == 30
