import json
from functools import cache
from pathlib import Path

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from dashboard import state, widgets
from dashboard.theme import GRADE_GLYPH, GRADE_STATUS, STATUS, bid_color, tokens
from ippes.graph import build_graph, to_rdf
from ippes.text import normalize

ASSETS = Path(__file__).resolve().parent.parent / "assets"


@cache
def vis_script() -> str:
    return (ASSETS / "vis-network.min.js").read_text(encoding="utf-8")


def vis_elements(graph, bid_filter: str | None, show_additional: bool) -> tuple[list, list]:
    t = tokens()
    order = {b: state.bid_order(b) for b in [n.split(":", 1)[1] for n, d in graph.nodes(data=True) if d["kind"] == "bid"]}
    keep = set()
    for node, data in graph.nodes(data=True):
        if data["kind"] == "bid" and bid_filter and node != f"bid:{bid_filter}":
            continue
        if data["kind"] == "passage" and bid_filter and not node.startswith(f"passage:{bid_filter}/"):
            continue
        if not show_additional and not _scored_view(graph, node, data["kind"]):
            continue
        keep.add(node)
    nodes = []
    for node, data in graph.nodes(data=True):
        if node not in keep:
            continue
        kind = data["kind"]
        style = {
            "category": {"shape": "box", "color": {"background": t["surface"], "border": t["ink2"]}, "font": {"color": t["ink"]}},
            "requirement": {"shape": "box", "color": {"background": t["ink"], "border": t["ink"]}, "font": {"color": t["surface"]}},
            "capability": {"shape": "diamond", "size": 11, "color": t["accent"], "font": {"color": t["ink"]}},
            "passage": {"shape": "dot", "size": 6, "color": t["ink2"], "font": {"color": t["ink2"], "size": 10}},
        }.get(kind, {"shape": "dot", "size": 24, "font": {"color": t["ink"], "size": 14}})
        if kind == "bid":
            style["color"] = bid_color(order[node.split(":", 1)[1]])
        nodes.append({"id": node, "label": data["label"], "title": data.get("title", data["label"]), **style})
    edges = []
    for source, target, data in graph.edges(data=True):
        if source not in keep or target not in keep:
            continue
        edge = {"from": source, "to": target, "color": t["rule"], "width": 1}
        if data["kind"] == "evidence":
            edge.update(color=STATUS[GRADE_STATUS[data["grade"]]], width=2, dashes=data["qualified"],
                        title=f"{data['grade']}{', qualified' if data['qualified'] else ''}")
        elif data["kind"] == "gap":
            edge.update(color=STATUS["critical"], width=1.5, dashes=True, title="not addressed")
        edges.append(edge)
    return nodes, edges


def _scored_view(graph, node: str, kind: str) -> bool:
    """Whether a node belongs to the view without unscored capabilities."""
    if kind == "capability":
        return any(graph.edges[node, s]["kind"] == "assessed_by" for s in graph.successors(node))
    if kind == "passage":
        return any(graph.edges[node, s]["kind"] == "evidence" for s in graph.successors(node))
    if kind == "category":
        return any(_scored_view(graph, s, "capability") for s in graph.successors(node))
    return True


def network_html(nodes: list, edges: list, height: int) -> str:
    t = tokens()
    safe = lambda value: json.dumps(value, ensure_ascii=False).replace("</", "<\\/")
    return f"""<div id="kg" style="height:{height}px;border:1px solid {t['rule']};border-radius:8px;background:{t['surface']}"></div>
<script>{vis_script()}</script>
<script>
const data = {{nodes: new vis.DataSet({safe(nodes)}), edges: new vis.DataSet({safe(edges)})}};
const options = {{
  physics: {{solver: "forceAtlas2Based", forceAtlas2Based: {{gravitationalConstant: -60, springLength: 90}},
             stabilization: {{iterations: 300}}}},
  interaction: {{hover: true, tooltipDelay: 120, navigationButtons: false, keyboard: true}},
  nodes: {{font: {{face: "Public Sans, system-ui, sans-serif", size: 12}}, borderWidth: 1}},
  edges: {{arrows: {{to: {{enabled: true, scaleFactor: 0.35}}}}, smooth: {{type: "continuous"}}}}
}};
const network = new vis.Network(document.getElementById("kg"), data, options);
network.once("stabilizationIterationsDone", () => network.fit());
</script>"""


def capability_map(evaluation, ontology) -> pd.DataFrame:
    rows = []
    for capability in ontology.capabilities:
        row = {"Capability": capability.name, "Category": capability.category}
        for result in evaluation.results:
            if capability.requirement_id:
                f = result.finding(capability.requirement_id)
                row[result.bid.name] = f"{GRADE_GLYPH[f.grade]} {capability.requirement_id}"
            else:
                count = sum(any(label in normalize(p.text) for label in capability.labels) for p in result.bid.passages)
                row[result.bid.name] = f"{count} passage{'s' if count != 1 else ''}" if count else "–"
        rows.append(row)
    order = {"Eligibility": 0, "Service delivery": 1, "Commercial": 2}
    frame = pd.DataFrame(rows)
    frame["_order"] = [(order.get(c.category, 3), c.requirement_id or c.name) for c in ontology.capabilities]
    return frame.sort_values("_order").drop(columns="_order")


def render() -> None:
    evaluation, ontology = state.evaluation(), state.ontology()
    st.title("Knowledge graph")
    widgets.lede("Requirements, the capabilities the ontology maps them to, and the passages that evidence them. "
                 "Evidence links take the colour of the grade; dashed links are qualified or missing.")
    names = {r.bid.id: r.bid.name for r in evaluation.results}
    a, b = st.columns([2, 1])
    choice = a.segmented_control("Show", ["All proposals", *names], format_func=lambda k: names.get(k, k),
                                 default="All proposals")
    show_additional = b.toggle("Unscored capabilities", value=False,
                               help="Capabilities vendors describe that the RFP does not score, such as allergen handling.")
    graph = build_graph(evaluation, ontology)
    nodes, edges = vis_elements(graph, None if choice in (None, "All proposals") else choice, show_additional)
    t = tokens()
    st.html('<div class="ippes-legend">'
            f'<span><i style="background:{t["ink"]}"></i>Requirement</span>'
            f'<span><i style="background:{t["accent"]};transform:rotate(45deg) scale(.8)"></i>Capability</span>'
            f'<span><i style="background:{t["ink2"]};border-radius:50%"></i>Passage</span>'
            + "".join(f'<span><i style="background:{STATUS[GRADE_STATUS[g]]}"></i>{GRADE_GLYPH[g]} {w}</span>'
                      for g, w in (("full", "Fully met"), ("partial", "Partially met"), ("absent", "Not addressed")))
            + "</div>")
    components.html(network_html(nodes, edges, 620), height=640)
    st.caption(f"{len(nodes)} nodes, {len(edges)} links. Drag to rearrange; hover a node for its text.")

    st.subheader("Capability map")
    st.caption("Ontology capabilities against each proposal: the grade where the RFP scores the capability, "
               "otherwise how many passages mention it.")
    table = capability_map(evaluation, ontology)
    st.dataframe(table, hide_index=True, width="stretch", height="content")
    st.download_button("Download the graph as RDF (Turtle)",
                       to_rdf(evaluation, ontology).serialize(format="turtle").encode(),
                       "ippes-knowledge-graph.ttl", "text/turtle")
