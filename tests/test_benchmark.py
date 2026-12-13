from ippes.benchmark import retrieval_benchmark
from ippes.case import load_case
from ippes.evaluate import run_benchmark
from ippes.ontology import Ontology
from ippes.retrieval import Retriever

CASE = load_case()
ONTOLOGY = Ontology.load()


def test_reworded_queries_are_judged_against_the_same_relevant_passages():
    variants = {"C2": ["Tender deposit instrument and its expiry"]}

    result = retrieval_benchmark(CASE, Retriever(ONTOLOGY, "bm25"), variants)

    # Ember has no relevant passage for C2, so only two queries count.
    assert [(q["bid"], q["requirement"], q["query"]) for q in result["queries"]] == [
        ("saffron", "C2", "Tender deposit instrument and its expiry"),
        ("palmyra", "C2", "Tender deposit instrument and its expiry"),
    ]


def test_benchmark_without_cached_models_reports_lexical_methods_and_rules(tmp_path):
    results = run_benchmark(CASE, ONTOLOGY, cache_dir=tmp_path)

    assert set(results["retrieval"]["rubric"]) == {"bm25", "bm25+concept", "bm25+expansion"}
    assert "dense" in results["unavailable"]
    rules = results["assessment"]["rules"]
    assert rules["accuracy"] == 1.0
    assert rules["scores"] == {"saffron": 96.0, "palmyra": 70.0, "ember": 28.5}
    assert rules["kendall_tau"] == 1.0
