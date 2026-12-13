from ippes.assessment import RuleAssessor, evaluate
from ippes.case import load_case
from ippes.ontology import Ontology
from ippes.report import committee_report, verify_citations
from ippes.retrieval import Retriever
from tests.fake_chat import ScriptedChat

CASE = load_case()
RESULTS = evaluate(CASE.bids, CASE.rubric, RuleAssessor(Retriever(Ontology.load(), "bm25+concept")))


def test_valid_citations_are_kept_and_unknown_ones_removed():
    text = "Fixed rates [palmyra:p5a] meet a surcharge [palmyra:p6a]; see also [palmyra:p9z] and [nobody:p1a]."

    checked, removed = verify_citations(text, CASE)

    assert "[palmyra:p5a]" in checked and "[palmyra:p6a]" in checked
    assert "[palmyra:p9z]" not in checked and "[nobody:p1a]" not in checked
    assert removed == 2


def test_llm_report_is_used_with_its_citations_checked():
    reply = {"content": "## Summary\nSaffron Table leads [saffron:p5b], invented [saffron:p8x].", "tool_calls": []}

    report = committee_report(CASE, RESULTS, [], [], ScriptedChat(lambda m, t: reply))

    assert report.source == "llm"
    assert "[saffron:p5b]" in report.markdown and "p8x" not in report.markdown
    assert report.removed_citations == 1


def test_template_report_lists_the_ranking_and_caveats_without_an_llm():
    report = committee_report(CASE, RESULTS, [], [], ScriptedChat(lambda m, t: None))

    assert report.source == "template"
    assert "1. Saffron Table: 96.0 / 100" in report.markdown
    assert "decision remains with the evaluation committee" in report.markdown


def test_report_prompt_includes_scores_and_requirement_grades():
    chat = ScriptedChat(lambda m, t: {"content": "## Summary", "tool_calls": []})

    committee_report(CASE, RESULTS, [], [], chat)

    prompt = chat.requests[0]["messages"][-1]["content"]
    assert "Palmyra Kitchens (palmyra): 70.0 / 100, rank 2" in prompt
    assert "C1 Firm, tax-inclusive rates: partial" in prompt
