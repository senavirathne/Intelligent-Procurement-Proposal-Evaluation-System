from ippes.assessment import RuleAssessor
from ippes.case import load_case
from ippes.judge import LlmAssessor
from ippes.ontology import Ontology
from ippes.retrieval import Retriever
from tests.fake_chat import ScriptedChat

CASE = load_case()
ONTOLOGY = Ontology.load()
C2 = CASE.rubric.requirement("C2")
RULES = RuleAssessor(Retriever(ONTOLOGY, "bm25+concept"))


def assess(reply, bid_id="saffron", requirement=C2):
    chat = ScriptedChat(lambda messages, tools: reply)
    assessor = LlmAssessor(Retriever(ONTOLOGY, "bm25+expansion"), chat, fallback=RULES)
    index = assessor.retriever.index(CASE.bid(bid_id))
    return assessor.assess(index, requirement), chat


def check(label, status, passage_id=None, quote=""):
    return {"label": label, "status": status, "passage_id": passage_id, "quote": quote}


ALL_MET = {"checks": [
    check("LKR 50,000 security", "met", "p5b", "bid guarantee is for LKR 50,000"),
    check("Eligible bank instrument", "met", "p5b", "issued by a licensed commercial bank operating in Sri Lanka"),
    check("Payable to CBSL", "met", "p5b", "payable to the Central Bank of Sri Lanka"),
    check("Valid through 30 April 2024", "met", "p5b", "valid until 30 April 2024"),
], "limitations": [], "summary": "Qualifying bid guarantee."}


def test_all_conditions_met_with_exact_quotes_is_full():
    finding, _ = assess(ALL_MET)

    assert finding.grade == "full"
    assert finding.assessor == "llm"
    assert finding.ungrounded == 0
    assert [e.passage.id for e in finding.evidence] == ["p5b"]
    assert "valid until 30 April 2024" in finding.evidence[0].quotes
    assert finding.summary == "Qualifying bid guarantee."


def test_a_quote_missing_from_the_passage_does_not_count():
    reply = {**ALL_MET, "checks": ALL_MET["checks"][:3] + [
        check("Valid through 30 April 2024", "met", "p5b", "valid until 31 December 2024")]}

    finding, _ = assess(reply)

    assert finding.grade == "partial"
    assert finding.missing == ("Valid through 30 April 2024",)
    assert finding.ungrounded == 1


def test_a_citation_outside_the_retrieved_passages_does_not_count():
    reply = {**ALL_MET, "checks": ALL_MET["checks"][:3] + [
        check("Valid through 30 April 2024", "met", "p9z", "valid until 30 April 2024")]}

    finding, _ = assess(reply)

    assert finding.grade == "partial"
    assert finding.ungrounded == 1


def test_a_contradicted_condition_caps_the_grade_and_is_shown_as_an_alert():
    reply = {"checks": [
        check("LKR 50,000 security", "met", "p5b", "Our bid guarantee for LKR 50,000"),
        check("Valid through 30 April 2024", "contradicted", "p5b", "gives an expiry of 15 April 2024"),
    ], "limitations": [], "summary": "Expires early."}

    finding, _ = assess(reply, bid_id="palmyra")

    assert finding.grade == "partial"
    assert finding.alerts[0][0].id == "p5b"
    assert "Valid through 30 April 2024" in finding.alerts[0][1]


def test_a_grounded_limitation_caps_an_otherwise_full_grade():
    reply = {**ALL_MET, "limitations": [
        {"passage_id": "p5b", "quote": "The original is available at tender opening", "reason": "Original only at opening"}]}

    finding, _ = assess(reply)

    assert finding.grade == "partial"


def test_no_condition_met_is_not_addressed():
    finding, _ = assess({"checks": [], "limitations": [], "summary": "Nothing relevant."}, bid_id="ember")

    assert finding.grade == "absent"
    assert finding.evidence == ()


def test_the_prompt_contains_only_the_assessed_bid():
    _, chat = assess(ALL_MET, bid_id="palmyra")

    prompt = chat.requests[0]["messages"][-1]["content"]
    assert "PK-G-09" in prompt
    assert "ST-BG-04" not in prompt and "Ember" not in prompt
    assert chat.requests[0]["json_output"]


def test_unreadable_reply_falls_back_to_the_rules():
    finding, _ = assess({"content": "I cannot answer that"})

    assert finding.assessor == "rules (fallback)"
    assert finding.grade == "full"


def test_outage_falls_back_to_the_rules():
    finding, _ = assess(None)

    assert finding.assessor == "rules (fallback)"
