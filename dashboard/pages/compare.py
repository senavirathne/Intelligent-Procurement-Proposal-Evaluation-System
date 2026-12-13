import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import state, widgets
from dashboard.theme import GRADE_GLYPH, bid_color, figure_layout, tokens

CATEGORIES = ("Eligibility", "Service delivery", "Commercial")


def category_points(result) -> dict[str, float]:
    return {c: sum(f.points for f in result.findings if f.requirement.category == c) for c in CATEGORIES}


def render() -> None:
    evaluation = state.evaluation()
    st.title("Compare proposals")
    widgets.lede("Hold the weights constant and see where two proposals differ, requirement by requirement.")
    names = {r.bid.id: r.bid.name for r in evaluation.results}
    ids = list(names)
    a_col, b_col = st.columns(2)
    a_id = a_col.selectbox("First proposal", ids, format_func=names.get, index=0)
    b_id = b_col.selectbox("Second proposal", [i for i in ids if i != a_id], format_func=names.get, index=0)
    a, b = evaluation.result(a_id), evaluation.result(b_id)

    for column, r in zip(st.columns(2), (a, b)):
        with column.container(border=True):
            st.metric(f"Rank {r.rank}: {r.bid.name}", f"{r.score:g} / 100")
            st.caption(f"{r.counts['full']} fully met, {r.counts['partial']} partially met, "
                       f"{r.counts['absent']} not addressed")

    weights = {c: sum(q.weight for q in evaluation.case.rubric.requirements if q.category == c) for c in CATEGORIES}
    t = tokens()
    fig = go.Figure()
    for r in (b, a):
        points = category_points(r)
        fig.add_bar(y=[f"{c} (of {weights[c]:g})" for c in CATEGORIES], x=[points[c] for c in CATEGORIES],
                    orientation="h", name=r.bid.name, marker=dict(color=bid_color(state.bid_order(r.bid.id))),
                    text=[f"{points[c]:g}" for c in CATEGORIES], textposition="outside",
                    textfont=dict(color=t["ink"]), cliponaxis=False,
                    hovertemplate="<b>%{x} points</b><br>" + r.bid.name + ", %{y}<extra></extra>")
    figure_layout(fig, height=300, legend=True)
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08, legend=dict(traceorder="reversed"))
    fig.update_xaxes(range=[0, max(weights.values()) * 1.12], title_text="Points earned")
    fig.update_yaxes(autorange="reversed")
    st.subheader("Points by category")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    rows = []
    for requirement in evaluation.case.rubric.requirements:
        fa, fb = a.finding(requirement.id), b.finding(requirement.id)
        rows.append({"Requirement": f"{requirement.id}  {requirement.title}", "Weight": requirement.weight,
                     a.bid.name: f"{GRADE_GLYPH[fa.grade]} {fa.points:g}", b.bid.name: f"{GRADE_GLYPH[fb.grade]} {fb.points:g}",
                     "Difference": fa.points - fb.points,
                     "Lead": "" if fa.points == fb.points else f"{a.bid.name if fa.points > fb.points else b.bid.name} "
                                                                 f"+{abs(fa.points - fb.points):g}"})
    frame = pd.DataFrame(rows).drop(columns="Difference")
    st.subheader("Requirement by requirement")
    st.dataframe(frame, hide_index=True, width="stretch", height=35 * (len(frame) + 1) + 3)

    st.subheader("What explains the gap")
    gaps = sorted(rows, key=lambda r: -abs(r["Difference"]))
    gap = a.score - b.score
    leader, trailer = (a, b) if gap >= 0 else (b, a)
    if gap == 0:
        st.markdown(f"The two proposals score the same. Their grades differ on "
                    f"{sum(1 for r in rows if r['Difference'])} requirement(s).")
    else:
        st.markdown(f"{leader.bid.name} leads {trailer.bid.name} by {abs(gap):g} points.")
    for row in [r for r in gaps if r["Difference"]][:3]:
        requirement_id = row["Requirement"].split()[0]
        behind = a if row["Difference"] < 0 else b
        clarification = evaluation.clarification(behind.bid.id, requirement_id)
        ask = f" Ask {behind.bid.name}: “{clarification.questions[0].text}”" if clarification else ""
        st.markdown(f"- **{row['Requirement']}**: {abs(row['Difference']):g} points.{ask}")
