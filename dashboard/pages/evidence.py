import html

import pandas as pd
import streamlit as st

from dashboard import state, widgets
from dashboard.theme import grade_label, risk_label
from ippes.case import ROOT

ASSESSORS = {"llm": "Graded by the DeepSeek judge from the cited quotes.",
             "rules": "Graded by the rule checks.",
             "rules (fallback)": "Graded by the rule checks because no DeepSeek reply was available."}


def render() -> None:
    evaluation = state.evaluation()
    st.title("Evidence")
    widgets.lede("Follow one requirement from the tender clause to the passages that decided its grade.")
    bids = {r.bid.id: r.bid.name for r in evaluation.results}
    requirements = {r.id: f"{r.id}  {r.title}" for r in evaluation.case.rubric.requirements}
    bid_ids, requirement_ids = list(bids), list(requirements)
    if st.query_params.get("bid") in bid_ids:
        state.select(st.query_params["bid"], st.query_params.get("requirement") if st.query_params.get("requirement") in requirement_ids else None)
    a, b = st.columns(2)
    bid_id = a.selectbox("Proposal", bid_ids, format_func=bids.get,
                         index=bid_ids.index(st.session_state.get("selected_bid", bid_ids[0]))
                         if st.session_state.get("selected_bid") in bid_ids else 0)
    requirement_id = b.selectbox("Requirement", requirement_ids, format_func=requirements.get,
                                 index=requirement_ids.index(st.session_state.get("selected_requirement", "E1")))
    state.select(bid_id, requirement_id)
    finding = evaluation.result(bid_id).finding(requirement_id)
    requirement = finding.requirement

    st.html(f"<h2 style='margin-bottom:.3rem'>{html.escape(requirement.id)} {html.escape(requirement.title)}</h2>"
            f"<div>{grade_label(finding.grade)}&nbsp; <b>{finding.points:g}</b> of {requirement.weight:g} points</div>")
    st.markdown(requirement.description)
    tender = evaluation.case.rubric.source
    st.caption(f"Tender clause: {requirement.clause}, [page {requirement.page} of the original tender]"
               f"({tender}#page={requirement.page}). {ASSESSORS.get(finding.assessor, finding.assessor)}")
    if finding.summary:
        st.info(finding.summary)
    supported, missing = st.columns(2)
    with supported:
        st.markdown("**Conditions supported**")
        st.markdown("\n".join(f"- ✓ {c}" for c in finding.covered) or "None")
    with missing:
        st.markdown("**Conditions not established**")
        st.markdown("\n".join(f"- {c}" for c in finding.missing) or "None")

    clarification = evaluation.clarification(bid_id, requirement_id)
    if clarification:
        with st.container(border=True):
            st.html(f"<b>Clarification for {html.escape(bids[bid_id])}</b>&nbsp; {risk_label(clarification.risk_level)}")
            st.markdown(clarification.gap)
            for q in clarification.questions:
                cites = f" (refers to {', '.join(q.cites)})" if q.cites and clarification.source == "llm" else ""
                st.markdown(f"> {q.text}{cites}")
            st.caption(f"{clarification.risk_reason} Drafted by {'DeepSeek' if clarification.source == 'llm' else 'template'}.")

    st.subheader(f"Cited passages ({len(finding.evidence)})")
    pdf = ROOT / "static" / "documents" / f"{bid_id}.pdf"
    if pdf.exists() and finding.evidence:
        pages = sorted({e.passage.page for e in finding.evidence})
        st.caption("Open in the proposal: " + ", ".join(
            f"[page {n}](app/static/documents/{bid_id}.pdf#page={n})" for n in pages))
    if not finding.evidence:
        st.markdown("No passage in this proposal supports any condition of the requirement. "
                    "The nearest retrieval candidates are listed below for checking.")
    for e in finding.evidence:
        widgets.passage_card(e.passage, e, bids[bid_id])

    with st.expander("Retrieval candidates and their signals"):
        st.caption(f"Ranked by the {evaluation.method} pipeline within this proposal only. "
                   "A candidate can rank highly and still earn no points.")
        rows = [{"Passage": h.passage.id, "Page": h.passage.page, "Fused score": round(h.score, 4),
                 **{name: (None if v is None else round(v, 4)) for name, v in h.signals.items()},
                 "Text": h.passage.text} for h in finding.candidates]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
