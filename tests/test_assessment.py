from ippes.assessment import RuleAssessor, evaluate, grade_from
from ippes.case import load_case
from ippes.ontology import Ontology
from ippes.retrieval import Retriever

CASE = load_case()
ASSESSOR = RuleAssessor(Retriever(Ontology.load(), "bm25+concept"))


def test_grade_is_absent_without_any_supported_check():
    assert grade_from(covered=[], missing=["a"], qualified=False) == "absent"


def test_grade_is_partial_when_a_check_is_missing_or_qualified():
    assert grade_from(covered=["a"], missing=["b"], qualified=False) == "partial"
    assert grade_from(covered=["a", "b"], missing=[], qualified=True) == "partial"


def test_grade_is_full_when_every_check_is_supported_without_qualification():
    assert grade_from(covered=["a", "b"], missing=[], qualified=False) == "full"


def test_rules_reproduce_the_javascript_scores_and_ranking():
    results = evaluate(CASE.bids, CASE.rubric, ASSESSOR)

    summary = [(r.bid.id, r.score, r.rank, r.counts) for r in results]
    assert summary == [
        ("saffron", 96.0, 1, {"full": 11, "partial": 1, "absent": 0}),
        ("palmyra", 70.0, 2, {"full": 5, "partial": 7, "absent": 0}),
        ("ember", 28.5, 3, {"full": 1, "partial": 5, "absent": 6}),
    ]


def test_rules_agree_with_every_reference_grade():
    results = evaluate(CASE.bids, CASE.rubric, ASSESSOR)

    disagreements = [
        (r.bid.id, f.requirement.id, f.grade)
        for r in results for f in r.findings
        if f.grade != CASE.judgment(r.bid.id, f.requirement.id).grade
    ]
    assert disagreements == []


def test_a_later_qualification_caps_the_price_finding():
    results = evaluate(CASE.bids, CASE.rubric, ASSESSOR)
    palmyra = next(r for r in results if r.bid.id == "palmyra")

    c1 = palmyra.finding("C1")
    assert c1.grade == "partial"
    assert c1.points == 6
    assert [(e.passage.id, e.alerts) for e in c1.evidence if e.alerts] == [("p6a", ("Qualification in the bid",))]


def test_missing_checks_are_listed_for_an_unaddressed_requirement():
    results = evaluate(CASE.bids, CASE.rubric, ASSESSOR)
    ember = next(r for r in results if r.bid.id == "ember")

    c2 = ember.finding("C2")
    assert c2.grade == "absent"
    assert c2.evidence == ()
    assert c2.missing == ("LKR 50,000 security", "Eligible bank instrument", "Payable to CBSL",
                          "Valid through 30 April 2024")
