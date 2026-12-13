from ippes.assessment import RuleAssessor, evaluate
from ippes.case import load_case
from ippes.clarify import ClarificationWriter
from ippes.ontology import Ontology
from ippes.retrieval import Retriever
from tests.fake_chat import ScriptedChat

CASE = load_case()
RESULTS = {r.bid.id: r for r in evaluate(CASE.bids, CASE.rubric, RuleAssessor(Retriever(Ontology.load(), "bm25+concept")))}
PALMYRA_C2 = RESULTS["palmyra"].finding("C2")
OTHER_NAMES = ["Saffron Table", "Ember & Grain"]


def writer(reply):
    chat = ScriptedChat(lambda messages, tools: reply)
    return ClarificationWriter(chat), chat


GOOD = {"gap": "The guarantee expires before 30 April 2024.",
        "risk": {"level": "high", "reason": "An expired bid security can make the bid inadmissible."},
        "questions": [{"text": "Can you provide a guarantee valid to 30 April 2024?", "cites": ["p5b"]}]}


def test_llm_draft_is_used_when_its_citations_belong_to_the_bid():
    clarification = writer(GOOD)[0].draft(PALMYRA_C2, CASE.bid("palmyra"), OTHER_NAMES)

    assert clarification.source == "llm"
    assert clarification.risk_level == "high"
    assert clarification.questions[0].cites == ("p5b",)
    assert clarification.points_at_stake == 4


def test_citations_to_unknown_passages_are_removed():
    reply = {**GOOD, "questions": [{"text": "Please confirm the expiry date.", "cites": ["p5b", "p9x"]}]}

    clarification = writer(reply)[0].draft(PALMYRA_C2, CASE.bid("palmyra"), OTHER_NAMES)

    assert clarification.questions[0].cites == ("p5b",)


def test_a_question_naming_another_bidder_is_dropped():
    reply = {**GOOD, "questions": [{"text": "Saffron Table offers a longer guarantee; can you match it?", "cites": []},
                                   {"text": "Please confirm the expiry date.", "cites": ["p5b"]}]}

    clarification = writer(reply)[0].draft(PALMYRA_C2, CASE.bid("palmyra"), OTHER_NAMES)

    assert [q.text for q in clarification.questions] == ["Please confirm the expiry date."]


def test_an_unusable_reply_falls_back_to_the_template():
    clarification = writer({"gap": "", "questions": []})[0].draft(PALMYRA_C2, CASE.bid("palmyra"), OTHER_NAMES)

    assert clarification.source == "template"
    assert clarification.questions[0].text.startswith("Could you provide the instrument showing amount")
    assert clarification.questions[0].cites == ("p5b",)


def test_outage_falls_back_to_the_template():
    clarification = writer(None)[0].draft(PALMYRA_C2, CASE.bid("palmyra"), OTHER_NAMES)

    assert clarification.source == "template"
    assert clarification.risk_level in ("high", "medium", "low")


def test_fully_met_requirements_need_no_clarification():
    assert writer(GOOD)[0].draft(RESULTS["saffron"].finding("C2"), CASE.bid("saffron"), OTHER_NAMES) is None


def test_prompt_contains_only_the_bid_being_asked():
    _, chat = writer(GOOD)
    ClarificationWriter(chat).draft(PALMYRA_C2, CASE.bid("palmyra"), OTHER_NAMES)

    prompt = chat.requests[0]["messages"][-1]["content"]
    assert "PK-G-09" in prompt and "ST-BG-04" not in prompt
    assert "Saffron" not in prompt


def test_template_gap_names_where_the_offer_is_qualified():
    clarification = ClarificationWriter.template(RESULTS["palmyra"].finding("C1"))

    assert clarification.gap == "Firm, tax-inclusive rates: the offer is qualified on p.6 (p6a)."


def test_template_gap_lists_missing_conditions_and_dated_qualifications():
    clarification = ClarificationWriter.template(PALMYRA_C2)

    assert clarification.gap == ("Bid security: Valid through 30 April 2024 not established, and the offer is qualified "
                                 "on p.5 (p5b): validity does not cover the required date.")
