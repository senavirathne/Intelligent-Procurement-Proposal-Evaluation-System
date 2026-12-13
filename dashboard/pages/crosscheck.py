import json

import pandas as pd
import streamlit as st

from dashboard import state, widgets

STATUS_TEXT = {
    "complete": "Finished",
    "step limit": "Stopped at the step limit",
    "unavailable": "Not run: the DeepSeek reply is not cached and no key is configured",
    "not run": "Not run yet",
}


def render() -> None:
    evaluation = state.evaluation()
    st.title("Cross-check")
    widgets.lede("An agent searches the proposals with retrieval tools, reads the automatic grades and records "
                 "contradictions, pending documents and outliers. Rule checks run alongside as a baseline.")
    names = {r.bid.id: r.bid.name for r in evaluation.results}
    bid_id = st.segmented_control("Proposal", list(names), format_func=names.get, default=list(names)[0])
    if not bid_id:
        return
    run = evaluation.agent_runs.get(bid_id)
    findings = evaluation.cross_check_findings(bid_id)

    status = STATUS_TEXT.get(run.status if run else "not run", run.status if run else "")
    st.markdown(f"**Agent run:** {status}" + (f", {len(run.steps)} tool calls." if run and run.steps else "."))
    if run and run.summary:
        st.info(run.summary)
    if (not run or run.status in ("not run", "unavailable")) and state.llm_live():
        if st.button(f"Run the cross-check for {names[bid_id]}", type="primary"):
            with st.spinner("The agent is checking the proposal…"):
                state.set_evaluation(state.evaluator().cross_check(evaluation, bid_id))
            st.rerun()

    if findings:
        frame = pd.DataFrame([{"Source": "Agent" if f.source == "agent" else "Rule check", "Kind": f.kind.replace("_", " "),
                               "Severity": f.severity, "Requirement": f.requirement_id or "",
                               "Passages": ", ".join(f.passage_ids), "Finding": f.statement} for f in findings])
        st.dataframe(frame, hide_index=True, width="stretch",
                     column_config={"Finding": st.column_config.TextColumn(width="large")})
    else:
        st.markdown("No cross-check findings for this proposal.")

    if run and run.steps:
        with st.expander(f"Agent trace ({len(run.steps)} tool calls)"):
            for i, step in enumerate(run.steps, start=1):
                st.markdown(f"**{i}. {step.tool}** `{json.dumps(step.arguments, ensure_ascii=False)}`")
                st.caption(step.result[:600] + ("…" if len(step.result) > 600 else ""))
