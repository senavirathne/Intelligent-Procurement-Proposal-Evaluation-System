"""The SKOS capability ontology in data/ontology.ttl."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rdflib import Graph, Namespace, URIRef
from rdflib.namespace import SKOS

from ippes.case import DATA
from ippes.text import normalize

IPPES = Namespace("https://example.org/ippes/schema#")


class ConceptMatcher:
    """Counts how many labels of each requirement concept a normalised text mentions."""

    def __init__(self, labels: dict[str, list[str]]):
        self.requirement_ids = list(labels)
        self.labels = [labels[r] for r in self.requirement_ids]

    def position(self, requirement_id: str) -> int:
        return self.requirement_ids.index(requirement_id)

    def counts(self, normalized_text: str) -> list[int]:
        return [sum(label in normalized_text for label in labels) for labels in self.labels]


@dataclass(frozen=True)
class Capability:
    iri: str
    name: str
    labels: tuple[str, ...]
    category: str
    definition: str
    requirement_id: str | None
    related: tuple[str, ...]


class Ontology:
    def __init__(self, graph: Graph):
        self.graph = graph
        self.capabilities = [self._capability(c) for c in self._leaf_concepts()]

    @classmethod
    def load(cls, path: Path = DATA / "ontology.ttl") -> Ontology:
        return cls(Graph().parse(path))

    def for_requirement(self, requirement_id: str) -> Capability:
        return next(c for c in self.capabilities if c.requirement_id == requirement_id)

    def concept_matcher(self) -> ConceptMatcher:
        """One concept per scored requirement, matched by every label of its capability."""
        return ConceptMatcher({c.requirement_id: list(c.labels) for c in self.capabilities if c.requirement_id})

    def expansion(self, requirement_id: str) -> str:
        """Capability labels to append to a requirement query."""
        return " ".join(self.for_requirement(requirement_id).labels)

    def tag(self, text: str) -> list[Capability]:
        """Capabilities whose labels the text mentions."""
        normalized = normalize(text)
        return [c for c in self.capabilities if any(label in normalized for label in c.labels)]

    def _leaf_concepts(self) -> list[URIRef]:
        return sorted({s for s, _, _ in self.graph.triples((None, SKOS.broader, None))}, key=str)

    def _capability(self, concept: URIRef) -> Capability:
        g = self.graph
        name = str(g.value(concept, SKOS.prefLabel))
        labels = [name, *(str(label) for label in g.objects(concept, SKOS.altLabel))]
        category = g.value(concept, SKOS.broader)
        requirement = g.value(concept, IPPES.assessedBy)
        return Capability(
            iri=str(concept), name=name,
            labels=tuple(dict.fromkeys(normalize(label) for label in labels)),
            category=str(g.value(category, SKOS.prefLabel)),
            definition=str(g.value(concept, SKOS.definition) or ""),
            requirement_id=str(requirement) if requirement else None,
            related=tuple(sorted(str(r) for r in g.objects(concept, SKOS.related))),
        )
