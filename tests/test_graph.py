from rdflib import Namespace

from ippes.case import load_case
from ippes.graph import build_graph, to_rdf
from ippes.llm import ChatModel
from ippes.models import JsonCache
from ippes.ontology import Ontology
from ippes.pipeline import Evaluator, Models
from tests.fakes import fake_embedder, fake_reranker

ONTOLOGY = Ontology.load()
EVALUATION = Evaluator(ONTOLOGY, Models(fake_embedder(), fake_reranker(), ChatModel("x", JsonCache(None))),
                       namespace="test-graph").evaluate(load_case(), cross_check=False)
GRAPH = build_graph(EVALUATION, ONTOLOGY)


def nodes_of(kind):
    return [n for n, data in GRAPH.nodes(data=True) if data["kind"] == kind]


def test_graph_holds_every_requirement_capability_category_and_bid():
    assert len(nodes_of("requirement")) == 12
    assert len(nodes_of("category")) == 4
    assert len(nodes_of("capability")) == len(ONTOLOGY.capabilities)
    assert sorted(nodes_of("bid")) == ["bid:ember", "bid:palmyra", "bid:saffron"]


def test_evidence_edges_carry_the_grade_and_any_qualification():
    edge = GRAPH.edges["passage:palmyra/p6a", "requirement:C1"]

    assert edge["kind"] == "evidence"
    assert edge["grade"] == "partial"
    assert edge["qualified"] is True


def test_unaddressed_requirements_appear_as_gap_edges():
    edge = GRAPH.edges["bid:ember", "requirement:C2"]

    assert edge["kind"] == "gap"


def test_capabilities_link_to_the_requirements_that_assess_them():
    assert GRAPH.has_edge("capability:BidSecurity", "requirement:C2")
    assert GRAPH.has_edge("category:Commercial", "capability:BidSecurity")


def test_passages_link_to_unscored_capabilities_they_mention():
    assert GRAPH.has_edge("passage:ember/p6c", "capability:CustomerFeedback")


def test_rdf_export_adds_findings_to_the_ontology():
    rdf = to_rdf(EVALUATION, ONTOLOGY)
    ippes = Namespace("https://example.org/ippes/schema#")

    findings = list(rdf.subjects(ippes.grade, None))
    assert len(findings) == 36
    assert len(rdf) > len(ONTOLOGY.graph)
