"""Knowledge graph of RFP requirements, ontology capabilities, bids and evidence passages."""
from __future__ import annotations

import networkx as nx
from rdflib import RDF, XSD, Graph, Literal, Namespace, URIRef

from ippes.ontology import IPPES, Ontology
from ippes.pipeline import Evaluation
from ippes.text import normalize

CASE_NS = Namespace("https://example.org/ippes/case/")


def build_graph(evaluation: Evaluation, ontology: Ontology) -> nx.DiGraph:
    g = nx.DiGraph()
    for capability in ontology.capabilities:
        cap = _capability_node(capability.iri)
        g.add_node(cap, kind="capability", label=capability.name, title=capability.definition)
        g.add_node(f"category:{capability.category.replace(' ', '')}", kind="category", label=capability.category)
        g.add_edge(f"category:{capability.category.replace(' ', '')}", cap, kind="broader")
        for related in capability.related:
            g.add_edge(cap, _capability_node(related), kind="related")
    for requirement in evaluation.case.rubric.requirements:
        node = f"requirement:{requirement.id}"
        g.add_node(node, kind="requirement", label=f"{requirement.id} {requirement.title}",
                   title=f"{requirement.weight} points. {requirement.description}")
        g.add_edge(_capability_node(ontology.for_requirement(requirement.id).iri), node, kind="assessed_by")
    unscored = [c for c in ontology.capabilities if c.requirement_id is None]
    for result in evaluation.results:
        bid = f"bid:{result.bid.id}"
        g.add_node(bid, kind="bid", label=result.bid.name, title=f"{result.score} / 100, rank {result.rank}")
        for finding in result.findings:
            requirement = f"requirement:{finding.requirement.id}"
            if finding.grade == "absent":
                g.add_edge(bid, requirement, kind="gap", grade="absent")
            for e in finding.evidence:
                passage = _passage_node(g, bid, e.passage)
                g.add_edge(passage, requirement, kind="evidence", grade=finding.grade, qualified=bool(e.alerts))
        for p in result.bid.passages:
            mentioned = [c for c in unscored if any(label in normalize(p.text) for label in c.labels)]
            for capability in mentioned:
                g.add_edge(_passage_node(g, bid, p), _capability_node(capability.iri), kind="mentions")
    return g


def to_rdf(evaluation: Evaluation, ontology: Ontology) -> Graph:
    """The ontology plus bids, passages and graded findings, as RDF for export."""
    rdf = Graph()
    for triple in ontology.graph:
        rdf.add(triple)
    rdf.bind("ippes", IPPES)
    rdf.bind("case", CASE_NS)
    for result in evaluation.results:
        bid = CASE_NS[f"bid/{result.bid.id}"]
        rdf.add((bid, RDF.type, IPPES.Bid))
        rdf.add((bid, IPPES.name, Literal(result.bid.name)))
        rdf.add((bid, IPPES.score, Literal(result.score, datatype=XSD.decimal)))
        rdf.add((bid, IPPES.rank, Literal(result.rank, datatype=XSD.integer)))
        for finding in result.findings:
            node = CASE_NS[f"finding/{result.bid.id}/{finding.requirement.id}"]
            rdf.add((node, RDF.type, IPPES.Finding))
            rdf.add((node, IPPES.bid, bid))
            rdf.add((node, IPPES.requirement, Literal(finding.requirement.id)))
            rdf.add((node, IPPES.capability, URIRef(ontology.for_requirement(finding.requirement.id).iri)))
            rdf.add((node, IPPES.grade, Literal(finding.grade)))
            rdf.add((node, IPPES.points, Literal(finding.points, datatype=XSD.decimal)))
            for e in finding.evidence:
                passage = CASE_NS[f"passage/{result.bid.id}/{e.passage.id}"]
                rdf.add((passage, RDF.type, IPPES.Passage))
                rdf.add((passage, IPPES.page, Literal(e.passage.page, datatype=XSD.integer)))
                rdf.add((passage, IPPES.text, Literal(e.passage.text)))
                rdf.add((node, IPPES.qualifiedBy if e.alerts else IPPES.supportedBy, passage))
    return rdf


def _capability_node(iri: str) -> str:
    return f"capability:{iri.rsplit('#', 1)[-1]}"


def _passage_node(g: nx.DiGraph, bid: str, passage) -> str:
    node = f"passage:{passage.bid_id}/{passage.id}"
    if node not in g:
        g.add_node(node, kind="passage", label=passage.id, title=f"Page {passage.page}: {passage.text}")
        g.add_edge(bid, node, kind="contains")
    return node
