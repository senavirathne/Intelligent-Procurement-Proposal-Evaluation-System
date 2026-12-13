import streamlit as st

from dashboard import state, widgets


def render() -> None:
    evaluation = state.evaluation()
    st.title("Committee briefing")
    source = ("written by DeepSeek from the evaluation results; every passage citation was checked"
              if evaluation.report.source == "llm" else "assembled from the evaluation results without an LLM")
    widgets.lede(f"A summary for the evaluation committee, {source}.")
    if evaluation.report.removed_citations:
        st.caption(f"{evaluation.report.removed_citations} citation(s) that named no real passage were removed.")
    if state.imported_ids():
        st.caption("This briefing covers the original three proposals; imported proposals are not included.")
    with st.container(border=True):
        st.markdown(evaluation.report.markdown)
    st.download_button("Download the briefing (Markdown)", evaluation.report.markdown.encode(),
                       "committee-briefing.md", "text/markdown")
