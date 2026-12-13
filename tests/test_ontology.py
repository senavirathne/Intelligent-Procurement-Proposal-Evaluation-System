from ippes.case import load_case
from ippes.ontology import Ontology
from ippes.text import normalize

CASE = load_case()
ONTOLOGY = Ontology.load()


def test_each_requirement_maps_to_one_capability_in_its_rubric_category():
    for requirement in CASE.rubric.requirements:
        capability = ONTOLOGY.for_requirement(requirement.id)

        assert capability.category == requirement.category


def test_capability_labels_cover_every_rubric_alias():
    for requirement in CASE.rubric.requirements:
        labels = set(ONTOLOGY.for_requirement(requirement.id).labels)

        assert {normalize(a) for a in requirement.aliases} <= labels


def test_unscored_capabilities_sit_under_additional_capability():
    unscored = [c for c in ONTOLOGY.capabilities if c.requirement_id is None]

    assert {c.category for c in unscored} == {"Additional capability"}
    assert "Allergen handling" in {c.name for c in unscored}


def test_tagging_finds_capabilities_named_in_a_passage():
    names = {c.name for c in ONTOLOGY.tag("The bank draft is ready and the van follows its route.")}

    assert names == {"Bid security", "Delivery logistics"}


def test_expansion_adds_the_capability_vocabulary():
    expansion = ONTOLOGY.expansion("C2")

    assert "bid bond" in expansion and "earnest money" in expansion

