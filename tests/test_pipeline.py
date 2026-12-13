import json

from ippes.case import load_case
from ippes.llm import ChatModel
from ippes.models import JsonCache
from ippes.ontology import Ontology
from ippes.pipeline import Evaluator, Models
from tests.fake_chat import ScriptedChat
from tests.fakes import fake_embedder, fake_reranker

CASE = load_case()


def models(chat):
    return Models(fake_embedder(), fake_reranker(), chat)


def offline_chat():
    return ChatModel("deepseek-flash", JsonCache(None), client=None)


def test_without_an_llm_the_pipeline_uses_rules_templates_and_skips_the_agent():
    evaluation = Evaluator(Ontology.load(), models(offline_chat()), namespace="test-pipeline-offline").evaluate(CASE)

    assert [(r.bid.id, r.score, r.rank) for r in evaluation.results] == [
        ("saffron", 96.0, 1), ("palmyra", 70.0, 2), ("ember", 28.5, 3)]
    assert evaluation.method == "hybrid+expansion"
    assert {f.assessor for r in evaluation.results for f in r.findings} == {"rules (fallback)"}
    assert len(evaluation.clarifications) == 19
    assert {c.source for c in evaluation.clarifications} == {"template"}
    assert {run.status for run in evaluation.agent_runs.values()} == {"unavailable"}
    assert any(f.requirement_id == "C1" for f in evaluation.rule_checks if f.bid_id == "palmyra")
    assert evaluation.report.source == "template"


def test_clarifications_are_ordered_by_points_at_stake():
    evaluation = Evaluator(Ontology.load(), models(offline_chat()), namespace="test-pipeline-order").evaluate(CASE)

    at_stake = [c.points_at_stake for c in evaluation.clarifications]
    assert at_stake == sorted(at_stake, reverse=True)


def test_with_an_llm_every_stage_uses_it():
    def reply(messages, tools):
        if tools:
            return {"content": "No issues found.", "tool_calls": []}
        prompt = messages[-1]["content"]
        if prompt.startswith("Requirement"):
            return {"checks": [], "limitations": [], "summary": "Nothing relevant."}
        if prompt.startswith("Bidder:"):
            return {"gap": "Missing.", "risk": {"level": "low", "reason": "Minor."},
                    "questions": [{"text": "Please clarify.", "cites": []}]}
        return {"content": "## Summary\nAll bids need review.", "tool_calls": []}

    evaluation = Evaluator(Ontology.load(), models(ScriptedChat(reply)), namespace="test-pipeline-llm").evaluate(CASE)

    assert {f.assessor for r in evaluation.results for f in r.findings} == {"llm"}
    assert all(r.score == 0 for r in evaluation.results)
    assert {c.source for c in evaluation.clarifications} == {"llm"}
    assert {run.status for run in evaluation.agent_runs.values()} == {"complete"}
    assert evaluation.report.source == "llm"


def test_an_imported_bid_is_assessed_and_ranked_with_the_others():
    evaluator = Evaluator(Ontology.load(), models(offline_chat()), namespace="test-pipeline-import")
    evaluation = evaluator.evaluate(CASE)
    raw = json.loads(json.dumps({"id": "import-1", "name": "Imported", "pages": [{"title": "Offer", "passages": [
        {"id": "p1a", "text": "Our bid guarantee for LKR 50,000 is payable to the Central Bank of Sri Lanka."}]}]}))

    from ippes.case import bid_from_dict
    updated = evaluator.add_bid(evaluation, bid_from_dict(raw))

    assert [r.bid.id for r in updated.results][-1] == "import-1"
    assert updated.result("import-1").finding("C2").grade == "partial"
    assert updated.agent_runs["import-1"].status == "not run"
