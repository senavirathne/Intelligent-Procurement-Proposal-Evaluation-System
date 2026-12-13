"""Rendering helpers shared by the dashboard pages."""
from __future__ import annotations

import html
import re

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import state
from dashboard.theme import GRADE_GLYPH, GRADE_STATUS, STATUS, bid_color, figure_layout, tokens
from ippes.assessment import BidResult, Evidence
from ippes.case import Passage
from ippes.pipeline import Evaluation


def lede(text: str) -> None:
    st.html(f'<p class="ippes-lede">{html.escape(text)}</p>')


def passage_card(passage: Passage, evidence: Evidence | None = None, bid_name: str = "") -> None:
    text = html.escape(passage.text)
    for quote in (evidence.quotes if evidence else ()):
        match = re.search(re.escape(html.escape(quote.strip())), text, flags=re.IGNORECASE)
        if match:
            text = text[:match.start()] + f"<mark>{match.group(0)}</mark>" + text[match.end():]
    notes = []
    if evidence and evidence.matched:
        notes.append("Supports: " + ", ".join(evidence.matched))
    if evidence and evidence.alerts:
        notes.append("Qualifies: " + ", ".join(evidence.alerts))
    where = f"{html.escape(bid_name)}, page {passage.page} ({html.escape(passage.page_title)}), passage {passage.id}"
    qualified = " qualified" if evidence and evidence.alerts else ""
    note_html = "".join(f'<div class="ippes-note">{html.escape(n)}</div>' for n in notes)
    st.html(f'<div class="ippes-passage{qualified}"><div class="where">{where}</div><div>{text}</div>{note_html}</div>')


def ledger_frame(evaluation: Evaluation) -> tuple[pd.DataFrame, list[str]]:
    """Requirements by bids. Each cell is a glyph and the points earned."""
    bids = [r.bid for r in sorted(evaluation.results, key=lambda r: state.bid_order(r.bid.id))]
    rows = []
    for requirement in evaluation.case.rubric.requirements:
        row = {"Requirement": f"{requirement.id}  {requirement.title}", "Weight": requirement.weight}
        for bid in bids:
            f = evaluation.result(bid.id).finding(requirement.id)
            row[bid.name] = f"{GRADE_GLYPH[f.grade]} {f.points:g}"
        rows.append(row)
    totals = {"Requirement": "Total", "Weight": 100}
    totals.update({b.name: f"{evaluation.result(b.id).score:g}" for b in bids})
    rows.append(totals)
    return pd.DataFrame(rows), [b.id for b in bids]


def ledger(evaluation: Evaluation, key: str = "ledger"):
    """Show the compliance ledger; return (bid_id, requirement_id) for a selected cell."""
    frame, bid_ids = ledger_frame(evaluation)
    t = tokens()
    names = list(frame.columns[2:])
    grades = {}
    for i, requirement in enumerate(evaluation.case.rubric.requirements):
        for name, bid_id in zip(names, bid_ids):
            grades[(i, name)] = evaluation.result(bid_id).finding(requirement.id).grade

    def paint(column: pd.Series):
        if column.name not in names:
            return [""] * len(column)
        styles = []
        for i in range(len(column)):
            grade = grades.get((i, column.name))
            styles.append(f"background-color: {t['tint'][GRADE_STATUS[grade]]}; color: {t['ink']}" if grade
                          else f"font-weight: 600; color: {t['ink']}")
        return styles

    styled = frame.style.apply(paint, axis=0)
    event = st.dataframe(styled, hide_index=True, width="stretch", key=key,
                         on_select="rerun", selection_mode="single-cell",
                         height="content",
                         column_config={"Requirement": st.column_config.TextColumn(width="large"),
                                        "Weight": st.column_config.NumberColumn(format="%d", width="small")})
    cells = getattr(event.selection, "cells", None) or []
    if cells:
        row, column = cells[0]
        if column in names and row < len(evaluation.case.rubric.requirements):
            return bid_ids[names.index(column)], evaluation.case.rubric.requirements[row].id
    return None


def grade_legend() -> None:
    t = tokens()
    items = [(g, w) for g, w in (("full", "Fully met, full points"), ("partial", "Partially met, half points"),
                                 ("absent", "Not addressed, no points"))]
    st.html('<div class="ippes-legend">' + "".join(
        f'<span><i style="background:{t["tint"][GRADE_STATUS[g]]};box-shadow:inset 0 0 0 1px {STATUS[GRADE_STATUS[g]]}">'
        f'</i>{GRADE_GLYPH[g]} {w}</span>' for g, w in items) + "</div>")


def standings(results: list[BidResult]) -> None:
    t = tokens()
    ordered = list(reversed(results))
    fig = go.Figure(go.Bar(
        x=[r.score for r in ordered], y=[f"{r.rank}. {r.bid.name}" for r in ordered], orientation="h",
        marker=dict(color=bid_color(0), line=dict(width=0)), width=0.5,
        text=[f"{r.score:g}" for r in ordered], textposition="outside", textfont=dict(color=t["ink"], size=14),
        cliponaxis=False,
        customdata=[[r.counts["full"], r.counts["partial"], r.counts["absent"]] for r in ordered],
        hovertemplate="<b>%{x} / 100</b><br>%{y}<br>%{customdata[0]} fully met, %{customdata[1]} partial, "
                      "%{customdata[2]} not addressed<extra></extra>"))
    figure_layout(fig, height=60 + 44 * len(results))
    fig.update_xaxes(range=[0, 108], dtick=25, title_text="Weighted compliance score (of 100)")
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def meter_list(rows: list[tuple[str, float, str]]) -> None:
    """Name, share of the limit (0 to 1) and the figure to print."""
    st.html("".join(
        f'<div class="ippes-meter"><span>{html.escape(name)}</span>'
        f'<div class="track"><div class="fill" style="width:{max(0.0, min(share, 1.0)) * 100:.1f}%"></div></div>'
        f'<span class="figure">{html.escape(figure)}</span></div>' for name, share, figure in rows))
