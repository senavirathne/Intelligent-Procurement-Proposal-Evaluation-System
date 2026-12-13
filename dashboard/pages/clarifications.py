import html

import pandas as pd
import streamlit as st

from dashboard import state, widgets
from dashboard.theme import grade_label, risk_label


def render() -> None:
    evaluation = state.evaluation()
    st.title("Clarifications")
    widgets.lede("Questions to send each bidder, ordered by the points at stake. Each question uses only that "
                 "bidder's own proposal.")
    names = {r.bid.id: r.bid.name for r in evaluation.results}
    a, b, c = st.columns(3)
    choice = a.selectbox("Proposal", ["all", *names], format_func=lambda k: names.get(k, "All proposals"))
    bids = list(names) if choice == "all" else [choice]
    risks = b.multiselect("Risk", ["high", "medium", "low"], default=["high", "medium", "low"],
                          format_func=str.capitalize)
    grade = c.segmented_control("Finding", ["All", "Partially met", "Not addressed"], default="All")
    wanted = {"All": {"partial", "absent"}, "Partially met": {"partial"}, "Not addressed": {"absent"}}[grade or "All"]
    shown = [x for x in evaluation.clarifications
             if x.bid_id in bids and x.risk_level in risks
             and evaluation.result(x.bid_id).finding(x.requirement_id).grade in wanted]
    st.caption(f"{len(shown)} of {len(evaluation.clarifications)} clarifications. "
               f"Drafted by DeepSeek: {sum(x.source == 'llm' for x in shown)}; by template: {sum(x.source == 'template' for x in shown)}.")

    for item in shown:
        finding = evaluation.result(item.bid_id).finding(item.requirement_id)
        with st.container(border=True):
            st.html(f"<b>{html.escape(names[item.bid_id])}</b>, {html.escape(item.requirement_id)} "
                    f"{html.escape(finding.requirement.title)}&nbsp; {grade_label(finding.grade)} "
                    f"{risk_label(item.risk_level)} <span class='ippes-note'>&nbsp;{item.points_at_stake:g} points at stake</span>")
            st.markdown(item.gap)
            for q in item.questions:
                cites = f" (refers to {', '.join(q.cites)})" if q.cites and item.source == "llm" else ""
                st.markdown(f"> {q.text}{cites}")
            if st.button("Open the evidence", key=f"ev-{item.bid_id}-{item.requirement_id}", type="tertiary"):
                state.select(item.bid_id, item.requirement_id)
                st.switch_page(st.session_state["pages"]["evidence"])

    table = pd.DataFrame([{"Bidder": names[x.bid_id], "Requirement": x.requirement_id, "Risk": x.risk_level,
                           "Points at stake": x.points_at_stake, "Gap": x.gap, "Question": q.text,
                           "Refers to": " ".join(q.cites), "Drafted by": x.source}
                          for x in shown for q in x.questions])
    st.download_button("Download these questions (CSV)", table.to_csv(index=False).encode(),
                       "clarifications.csv", "text/csv", disabled=table.empty)
