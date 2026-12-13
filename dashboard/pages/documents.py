import streamlit as st

from dashboard import state, widgets
from ippes.case import ROOT
from ippes.ingest import ImportError_, read_bid

DOCUMENTS = ROOT / "coursework" / "documents"


def render() -> None:
    evaluation = state.evaluation()
    st.title("Documents")
    widgets.lede("The historical tender, the coursework RFP adapted from it, and the proposals. "
                 "You can also add a proposal of your own for this session.")
    st.subheader("Case documents")
    st.markdown(f"[Original CBSL tender, 25 February 2024 (16 pages)]({evaluation.case.rubric.source}): "
                "the historical source. Its selection clause names cost, quality and financial soundness; "
                "the numeric weights belong to the coursework.")
    files = [("Coursework RFP", "tender-brief.pdf")] + [(b.name, f"{b.id}.pdf") for b in evaluation.case.bids
                                                         if (DOCUMENTS / f"{b.id}.pdf").exists()]
    for column, (title, name) in zip(st.columns(len(files)), files):
        column.download_button(title, (DOCUMENTS / name).read_bytes(), name, "application/pdf",
                               width="stretch")
    with st.expander("How each requirement maps to the original tender"):
        st.markdown((DOCUMENTS / "source-map.md").read_text(encoding="utf-8"))

    st.subheader("Add a proposal")
    st.markdown("Upload a searchable PDF, a text file (blank lines between paragraphs), or a JSON bid in the "
                "layout of data/bids.json. It is scored against the same requirements and appears on every page.")
    st.caption("Uploaded proposals stay in this browser session's memory and disappear when you close it. "
               + ("When a DeepSeek key is configured, the proposal's passages are sent to DeepSeek's API for "
                  "grading, so upload only material you may share with that provider."
                  if state.llm_live() else "No LLM is configured here, so uploads are graded by the rule checks."))
    imported = state.imported_ids()
    upload = st.file_uploader("Proposal file", type=["pdf", "txt", "json"],
                              disabled=len(imported) >= state.MAX_IMPORTS, key=f"upload-{len(imported)}")
    if len(imported) >= state.MAX_IMPORTS:
        st.caption(f"Remove an uploaded proposal to add another; the limit is {state.MAX_IMPORTS} per session.")
    if upload is not None:
        try:
            bid = read_bid(upload.name, upload.getvalue())
        except ImportError_ as error:
            st.error(str(error))
        else:
            with st.spinner(f"Scoring {bid.name}…"):
                updated = state.evaluator().add_bid(evaluation, bid)
            state.set_evaluation(updated)
            result = updated.result(bid.id)
            st.success(f"Added {bid.name}: {result.score:g} / 100, rank {result.rank}, "
                       f"from {len(bid.passages)} passages on {bid.page_count} page(s).")
            st.rerun()
    for bid_id in imported:
        bid = evaluation.case.bid(bid_id)
        left, right = st.columns([4, 1])
        left.markdown(f"**{bid.name}**, {len(bid.passages)} passages, {evaluation.result(bid_id).score:g} / 100")
        if right.button("Remove", key=f"remove-{bid_id}"):
            state.remove_import(bid_id)
            st.rerun()
