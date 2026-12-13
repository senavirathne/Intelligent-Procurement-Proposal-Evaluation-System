import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import state, widgets
from dashboard.theme import figure_layout, tokens
from ippes.case import ROOT


def dumbbell(rubric: dict, reworded: dict) -> go.Figure:
    t = tokens()
    dark_step, light_step = t["dumbbell"]
    methods = [m for m in rubric if m in reworded][::-1]
    fig = go.Figure()
    for m in methods:
        fig.add_scatter(x=[reworded[m]["MAP"], rubric[m]["MAP"]], y=[m, m], mode="lines",
                        line=dict(color=t["axis"], width=2), hoverinfo="skip", showlegend=False)
    for name, values, color in (("Rubric wording", rubric, dark_step), ("Reworded queries", reworded, light_step)):
        fig.add_scatter(x=[values[m]["MAP"] for m in methods], y=methods, mode="markers", name=name,
                        marker=dict(size=11, color=color, line=dict(color=t["surface"], width=2)),
                        hovertemplate="<b>MAP %{x:.3f}</b><br>%{y}, " + name.lower() + "<extra></extra>")
    figure_layout(fig, height=70 + 38 * len(methods), legend=True)
    fig.update_xaxes(range=[0.6, 1.0], dtick=0.1, title_text="Mean average precision")
    return fig


def render() -> None:
    st.title("Evaluation")
    results = state.benchmark()
    if not results:
        st.markdown("No benchmark results yet. Run `python -m ippes.evaluate --write`.")
        return
    widgets.lede("How well retrieval finds the evidence the reference marks as relevant, and how closely the "
                 "grades agree with the reference judgments. Figures come from evaluation/results.json.")
    retrieval = results["retrieval"]
    st.subheader("Retrieval: rubric wording against reworded queries")
    st.caption("30 queries use the rubric's wording; 60 reword the same requirements as a committee member might. "
               f"The deployed pipeline is {results['models']['pipeline']}.")
    st.plotly_chart(dumbbell(retrieval["rubric"], retrieval["reworded"]), width="stretch",
                    config={"displayModeBar": False})
    tabs = st.tabs(["Rubric wording", "Reworded queries"])
    for tab, setting in zip(tabs, ("rubric", "reworded")):
        frame = pd.DataFrame(retrieval[setting]).T
        p_values = results["significance"]["vs_bm25"].get(setting, {})
        frame["p vs BM25 (MAP)"] = [f"{p_values[m]:.4f}" if m in p_values else "baseline" for m in frame.index]
        tab.dataframe(frame, width="stretch")
    if results["unavailable"]:
        st.caption("Not yet computed: " + ", ".join(results["unavailable"]) + ".")

    st.subheader("Grading against the reference")
    grading = pd.DataFrame([{"Assessor": "DeepSeek judge" if name == "llm" else "Rule checks",
                             "Accuracy": a["accuracy"], "Macro F1": a["macro_f1"],
                             "Score error (MAE)": a["score_mae"], "Kendall tau": a["kendall_tau"]}
                            for name, a in results["assessment"].items()])
    st.dataframe(grading, hide_index=True, width="stretch")
    llm = results["assessment"].get("llm")
    if llm:
        st.caption(f"The judge fell back to rules {llm['fallbacks']} time(s), {llm['ungrounded_citations']} "
                   f"unsupported citation(s) were rejected, and its agreement with the rules is Cohen's kappa "
                   f"{llm['kappa_with_rules']}.")
        confusion = pd.DataFrame(llm["confusion"]).T
        confusion.index = [f"Reference {i}" for i in confusion.index]
        st.dataframe(confusion.rename(columns=lambda c: f"Judge {c}"), width="stretch")

    st.subheader("Cross-check recall of known issues")
    cross = results["cross_check"]
    widgets.meter_list([("Agent" if s == "agent" else "Rule checks", cross[s]["recall"],
                         f"{cross[s]['issues_found']} / {cross[s]['issues']}") for s in ("agent", "rules")])
    st.caption("15 issues authored from the fictional bids (evaluation/known_issues.json). "
               "An issue counts as found when a finding cites one of its passages.")

    st.subheader("Clarification checks")
    c = results["clarifications"]
    st.markdown(f"{c['count']} clarifications, {c['questions']} questions. {c['questions_citing_the_bid']} questions "
                f"cite the bidder's own passages, and {c['questions_naming_another_bidder']} name another bidder. "
                "Expert ratings go in evaluation/clarification_review.csv.")
    per_query = ROOT / "evaluation" / "retrieval_per_query.csv"
    if per_query.exists():
        st.download_button("Download per-query retrieval results (CSV)", per_query.read_bytes(),
                           "retrieval_per_query.csv", "text/csv")
