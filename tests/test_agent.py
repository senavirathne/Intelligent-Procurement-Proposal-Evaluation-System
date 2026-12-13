import json

from ippes.agent import CrossCheckAgent, rule_cross_check
from ippes.assessment import RuleAssessor, evaluate
from ippes.case import load_case
from ippes.ontology import Ontology
from ippes.retrieval import Retriever
from tests.fake_chat import ScriptedChat

CASE = load_case()
RETRIEVER = Retriever(Ontology.load(), "bm25+expansion")
RESULTS = evaluate(CASE.bids, CASE.rubric, RuleAssessor(Retriever(Ontology.load(), "bm25+concept")))


def call(name, **arguments):
    return {"id": f"call_{name}", "name": name, "arguments": json.dumps(arguments)}


def scripted(*turns):
    """Each turn is a list of tool calls, or a string for the final answer."""
    queue = list(turns)

    def reply(messages, tools):
        turn = queue.pop(0) if queue else "Done."
        return {"content": turn, "tool_calls": []} if isinstance(turn, str) else {"content": None, "tool_calls": turn}
    return ScriptedChat(reply)


def agent(chat, max_steps=8):
    return CrossCheckAgent(chat, RETRIEVER, CASE, RESULTS, max_steps=max_steps)


def test_agent_searches_records_a_cited_finding_and_summarises():
    chat = scripted(
        [call("search_bid", bid_id="palmyra", query="fuel surcharge on menu rates")],
        [call("record_finding", kind="contradiction", requirement_id="C1", passage_ids=["p5a", "p6a"],
              statement="Fixed rates on p.5 are overridden by the fuel surcharge rider on p.6.", severity="high")],
        "Palmyra's price commitment is qualified by a surcharge rider.",
    )

    run = agent(chat).run("palmyra")

    assert run.status == "complete"
    assert [s.tool for s in run.steps] == ["search_bid", "record_finding"]
    assert [(f.kind, f.passage_ids, f.severity) for f in run.findings] == [("contradiction", ("p5a", "p6a"), "high")]
    assert run.summary.startswith("Palmyra's price commitment")
    tool_reply = chat.requests[1]["messages"][-1]
    assert tool_reply["role"] == "tool" and "p6a" in tool_reply["content"]


def test_findings_must_cite_passages_of_the_bid_under_review():
    chat = scripted(
        [call("record_finding", kind="contradiction", requirement_id="C1", passage_ids=["p9z"],
              statement="Unsupported.", severity="high")],
        "No findings.",
    )

    run = agent(chat).run("palmyra")

    assert run.findings == ()
    assert "p9z" in run.steps[0].result


def test_agent_can_read_the_assessment_and_other_bids():
    chat = scripted(
        [call("get_assessment", bid_id="ember", requirement_id="C1"),
         call("search_bid", bid_id="saffron", query="lunch price per head")],
        "Compared prices.",
    )

    run = agent(chat).run("ember")

    assert '"grade": "partial"' in run.steps[0].result
    assert "1,250" in run.steps[1].result


def test_run_stops_at_the_step_limit():
    chat = ScriptedChat(lambda messages, tools: {"content": None, "tool_calls": [call("search_bid", bid_id="ember", query="notice")]})

    run = agent(chat, max_steps=3).run("ember")

    assert run.status == "step limit"
    assert len(run.steps) == 3


def test_run_without_the_llm_is_unavailable():
    run = agent(ScriptedChat(lambda messages, tools: None)).run("ember")

    assert run.status == "unavailable"
    assert run.findings == ()


def test_rule_cross_check_flags_qualified_commitments_and_pending_documents():
    findings = rule_cross_check(CASE.bid("palmyra"), next(r for r in RESULTS if r.bid.id == "palmyra"))

    kinds = {(f.kind, f.requirement_id) for f in findings}
    assert ("contradiction", "C1") in kinds
    assert any(f.kind == "pending_document" and "p2b" in f.passage_ids for f in findings)


def test_offering_a_service_on_request_is_not_a_pending_document():
    saffron = next(r for r in RESULTS if r.bid.id == "saffron")

    findings = rule_cross_check(CASE.bid("saffron"), saffron)

    assert not any(f.kind == "pending_document" and "p3a" in f.passage_ids for f in findings)


def test_record_finding_accepts_none_for_a_general_finding():
    chat = scripted(
        [call("record_finding", kind="outlier", requirement_id="none", passage_ids=["p5a"],
              statement="Lunch prices are about half those of the other bids.", severity="medium")],
        "Done.",
    )

    run = agent(chat).run("ember")

    assert [(f.kind, f.requirement_id) for f in run.findings] == [("outlier", None)]
