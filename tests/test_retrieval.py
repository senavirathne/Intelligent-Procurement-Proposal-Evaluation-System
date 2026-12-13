import pytest

from ippes.benchmark import retrieval_benchmark
from ippes.case import load_case
from ippes.ontology import Ontology
from ippes.retrieval import Retriever, reciprocal_rank_fusion
from ippes.vectorstore import VectorStore
from tests.fakes import fake_embedder, fake_reranker

CASE = load_case()
ONTOLOGY = Ontology.load()


def ranked_ids(retriever, bid_id, requirement_id):
    index = retriever.index(CASE.bid(bid_id))
    return [h.passage.id for h in retriever.rank(index, CASE.rubric.requirement(requirement_id))]


def test_hits_come_only_from_the_searched_bid():
    retriever = Retriever(ONTOLOGY, "bm25")
    index = retriever.index(CASE.bid("palmyra"))

    hits = retriever.rank(index, CASE.rubric.requirement("C2"))

    assert len(hits) == 18
    assert {h.passage.bid_id for h in hits} == {"palmyra"}


def test_bm25_finds_the_bid_guarantee_passage_first():
    retriever = Retriever(ONTOLOGY, "bm25")
    index = retriever.index(CASE.bid("saffron"))

    best = retriever.rank(index, CASE.rubric.requirement("C2"))[0]

    assert best.passage.id == "p5b"
    assert best.signals["bm25"] == 1.0


def test_concept_signal_counts_label_mentions():
    concepts = ONTOLOGY.concept_matcher()

    counts = concepts.counts("the bid guarantee is a bank draft from our bank")

    assert counts[concepts.position("C2")] == 2


def test_expansion_adds_capability_labels_to_the_lexical_query():
    retriever = Retriever(ONTOLOGY, "bm25+expansion")

    query = retriever.lexical_query(CASE.rubric.requirement("C2"))

    assert query.startswith("Bid security Identify qualifying")
    assert "earnest money" in query


def test_a_reworded_query_replaces_the_requirement_text_before_expansion():
    retriever = Retriever(ONTOLOGY, "bm25+expansion")

    query = retriever.lexical_query(CASE.rubric.requirement("C2"), "Tender deposit and its expiry")

    assert query.startswith("Tender deposit and its expiry bid security")


def test_reciprocal_rank_fusion_prefers_items_both_signals_rank_highly():
    # Ranks: item 0 is 1st and 2nd, item 1 is 2nd and 3rd, item 2 is 3rd and 1st.
    fused = reciprocal_rank_fusion([[0.9, 0.8, 0.1], [0.8, 0.1, 0.9]], k=60)

    assert fused == pytest.approx([1 / 61 + 1 / 62, 1 / 62 + 1 / 63, 1 / 63 + 1 / 61])
    assert fused[0] > fused[2] > fused[1]


def test_passages_missing_from_a_signal_get_no_fusion_credit_from_it():
    fused = reciprocal_rank_fusion([[0.9, 0.5, 0.1], [None, 0.7, None]], k=60)

    assert fused == pytest.approx([1 / 61, 1 / 62 + 1 / 61, 1 / 63])


def test_dense_and_hybrid_methods_use_the_vector_store():
    store = VectorStore(fake_embedder(), namespace="test-retrieval")
    try:
        retriever = Retriever(ONTOLOGY, "hybrid", store=store)
        index = retriever.index(CASE.bid("saffron"))

        best = retriever.rank(index, CASE.rubric.requirement("C2"))[0]

        assert best.passage.id == "p5b"
        assert set(best.signals) == {"bm25", "dense"}
    finally:
        store.drop()


def test_reranking_reorders_only_the_top_candidates():
    store = VectorStore(fake_embedder(), namespace="test-rerank")
    try:
        plain = Retriever(ONTOLOGY, "hybrid+expansion", store=store)
        reranked = Retriever(ONTOLOGY, "hybrid+expansion+rerank", store=store, reranker=fake_reranker(), rerank_depth=5)

        before = ranked_ids(plain, "palmyra", "C1")
        after = ranked_ids(reranked, "palmyra", "C1")

        assert sorted(after[:5]) == sorted(before[:5])
        assert after[5:] == before[5:]
    finally:
        store.drop()


def test_methods_needing_a_model_require_it():
    with pytest.raises(ValueError, match="vector store"):
        Retriever(ONTOLOGY, "dense")
    with pytest.raises(ValueError, match="reranker"):
        Retriever(ONTOLOGY, "hybrid+expansion+rerank", store=VectorStore(fake_embedder(), namespace="unused"))


@pytest.mark.parametrize("method", ["bm25", "bm25+concept"])
def test_lexical_methods_reproduce_the_javascript_benchmark(method):
    # evaluation/results.json from the JavaScript harness reported these means for both methods.
    mean = retrieval_benchmark(CASE, Retriever(ONTOLOGY, method))["mean"]

    assert round(mean["P@3"], 4) == 0.3444
    assert round(mean["R@3"], 4) == 0.95
    assert round(mean["MAP"], 4) == 0.9605
    assert round(mean["nDCG@3"], 4) == 0.9616


def test_benchmark_skips_queries_without_relevant_passages():
    result = retrieval_benchmark(CASE, Retriever(ONTOLOGY, "bm25"))

    assert len(result["queries"]) == 30


def test_free_text_search_returns_the_top_passages_of_one_bid():
    retriever = Retriever(ONTOLOGY, "bm25+expansion")
    index = retriever.index(CASE.bid("palmyra"))

    hits = retriever.search(index, "fuel surcharge diesel", k=2)

    assert [h.passage.id for h in hits][0] == "p6a"
    assert len(hits) == 2
