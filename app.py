"""IPPES dashboard: streamlit run app.py"""
import streamlit as st

from dashboard import theme
from dashboard.pages import about, clarifications, compare, crosscheck, documents, evaluation, evidence, graph, overview, report

st.set_page_config(page_title="IPPES: catering tender evaluation", page_icon="static/favicon.svg", layout="wide")
theme.apply_css()

PAGES = {
    "overview": st.Page(overview.render, title="Overview", url_path="overview", default=True),
    "evidence": st.Page(evidence.render, title="Evidence", url_path="evidence"),
    "compare": st.Page(compare.render, title="Compare", url_path="compare"),
    "clarifications": st.Page(clarifications.render, title="Clarifications", url_path="clarifications"),
    "crosscheck": st.Page(crosscheck.render, title="Cross-check", url_path="cross-check"),
    "graph": st.Page(graph.render, title="Knowledge graph", url_path="knowledge-graph"),
    "report": st.Page(report.render, title="Briefing", url_path="briefing"),
    "evaluation": st.Page(evaluation.render, title="Evaluation", url_path="evaluation"),
    "documents": st.Page(documents.render, title="Documents", url_path="documents"),
    "about": st.Page(about.render, title="How it works", url_path="how-it-works"),
}
st.session_state["pages"] = PAGES
st.navigation(list(PAGES.values()), position="top").run()
