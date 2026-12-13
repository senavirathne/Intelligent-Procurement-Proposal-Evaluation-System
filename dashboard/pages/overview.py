import streamlit as st

from dashboard import state, widgets


def guidance(evaluation) -> list[dict]:
    """For each proposal, the requirement that costs it most and what the cross-check found."""
    items = []
    for result in evaluation.results:
        weak = sorted((f for f in result.findings if f.grade != "full"), key=lambda f: f.points - f.requirement.weight)
        conflicts = sum(f.kind == "contradiction" for f in evaluation.cross_check_findings(result.bid.id))
        if not weak:
            items.append({"result": result, "finding": None, "conflicts": conflicts,
                          "text": "Fully meets every requirement. Verify the original documents it cites."})
            continue
        worst = weak[0]
        lost = worst.requirement.weight - worst.points
        items.append({"result": result, "finding": worst, "conflicts": conflicts,
                      "text": f"Loses most on {worst.requirement.id} {worst.requirement.title.lower()} "
                              f"({lost:g} of {worst.requirement.weight:g} points). {worst.requirement.risk}"})
    return items


def render() -> None:
    evaluation = state.evaluation()
    st.title("Catering tender evaluation")
    widgets.lede(f"{len(evaluation.results)} proposals for catering at the Centre for Banking Studies "
                 f"(CBSL tender {evaluation.case.rubric.reference}), scored against "
                 f"{len(evaluation.case.rubric.requirements)} weighted requirements. The bids are fictional; "
                 "the tender is historical.")
    left, right = st.columns([1.05, 1], gap="large")
    with left:
        st.subheader("Standings")
        widgets.standings(evaluation.results)
        st.caption(state.assessor_note(evaluation))
        high = [c for c in evaluation.clarifications if c.risk_level == "high"]
        tiles = st.columns(3)
        tiles[0].metric("Open clarifications", len(evaluation.clarifications))
        tiles[1].metric("High risk", len(high))
        tiles[2].metric("Cross-check findings", len(evaluation.cross_check_findings()))
    with right:
        st.subheader("Where to look next")
        for i, item in enumerate(guidance(evaluation)):
            result = item["result"]
            with st.container(border=True):
                st.markdown(f"**{result.bid.name}**, rank {result.rank} with {result.score:g} points")
                note = (f" The cross-check flags {item['conflicts']} conflicting statement"
                        f"{'s' if item['conflicts'] != 1 else ''}." if item["conflicts"] else "")
                st.markdown(item["text"] + note)
                if item["finding"] is not None and st.button(
                        f"Open {item['finding'].requirement.id} evidence", key=f"go{i}", type="tertiary"):
                    state.select(result.bid.id, item["finding"].requirement.id)
                    st.switch_page(st.session_state["pages"]["evidence"])
        if evaluation.lexical_bids:
            st.caption("Dense retrieval was unavailable for " + ", ".join(sorted(evaluation.lexical_bids))
                       + "; those proposals were searched lexically.")
    st.subheader("Compliance ledger")
    st.caption("Points earned per requirement. Select a cell to open the evidence behind it.")
    widgets.grade_legend()
    selected = widgets.ledger(evaluation)
    if selected:
        state.select(*selected)
        st.switch_page(st.session_state["pages"]["evidence"])
