"""Colour tokens, page CSS and the Plotly template, for light and dark themes."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

# Bid identity: categorical slots in fixed order, assigned by case order (never by rank).
BID_COLORS = {
    "light": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
    "dark": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
}
# Grades and risk are states: status colours, always shown with a glyph and a word.
STATUS = {"good": "#0aac23", "warning": "#fbb315", "serious": "#f18a59", "critical": "#dc3c3d"}
GRADE_STATUS = {"full": "good", "partial": "warning", "absent": "critical"}
GRADE_GLYPH = {"full": "✓", "partial": "½", "absent": "✕"}
RISK_STATUS = {"low": "warning", "medium": "serious", "high": "critical"}

TOKENS = {
    "light": {"page": "#f6f7f9", "surface": "#ffffff", "ink": "#1d2a36", "ink2": "#5b6673", "rule": "#dde2e8",
              "grid": "#e7e7e7", "axis": "#c2c2c2", "accent": "#4b3c8f", "wash": "#eef0fa",
              "tint": {"good": "#e2f4e5", "warning": "#fff2d1", "serious": "#fde6da", "critical": "#fbe2e2"},
              "dumbbell": ("#1757ac", "#6aabf1")},
    "dark": {"page": "#14181d", "surface": "#1b2027", "ink": "#e8ecf1", "ink2": "#9aa5b1", "rule": "#303842",
             "grid": "#303030", "axis": "#474747", "accent": "#a99cf0", "wash": "#262338",
             "tint": {"good": "#173a1e", "warning": "#3d3214", "serious": "#3f2a1f", "critical": "#401d1e"},
             "dumbbell": ("#6aabf1", "#1757ac")},
}


def mode() -> str:
    theme = getattr(st.context, "theme", None)
    return "dark" if theme is not None and theme.type == "dark" else "light"


def tokens() -> dict:
    return TOKENS[mode()]


def bid_color(case_order: int) -> str:
    colors = BID_COLORS[mode()]
    return colors[case_order % len(colors)]


def apply_css() -> None:
    t = tokens()
    st.html(f"""<style>
    .block-container {{ max-width: 1240px; padding-top: 4.2rem; }}
    h1, h2, h3 {{ letter-spacing: -0.01em; }}
    .ippes-lede {{ color: {t['ink2']}; max-width: 72ch; margin: -0.4rem 0 1.2rem; font-size: 1.02rem; }}
    .ippes-grade {{ display: inline-flex; gap: .35rem; align-items: center; padding: .1rem .55rem;
        border-radius: 999px; font-weight: 600; font-size: .86rem; color: {t['ink']}; white-space: nowrap; }}
    .ippes-passage {{ border-left: 3px solid {t['rule']}; padding: .55rem .9rem; margin: .5rem 0 .9rem;
        background: {t['surface']}; border-radius: 0 6px 6px 0; }}
    .ippes-passage.qualified {{ border-left-color: {STATUS['critical']}; }}
    .ippes-passage .where {{ color: {t['ink2']}; font-size: .84rem; margin-bottom: .25rem; }}
    .ippes-passage mark {{ background: {t['wash']}; color: inherit; padding: 0 .12rem;
        box-shadow: inset 0 -2px 0 {t['accent']}; }}
    .ippes-note {{ color: {t['ink2']}; font-size: .88rem; }}
    .ippes-meter {{ display: grid; grid-template-columns: minmax(9rem, 14rem) 1fr 5rem; gap: .9rem;
        align-items: center; margin: .45rem 0; }}
    .ippes-meter .track {{ height: 8px; border-radius: 4px; background: {t['wash']}; }}
    .ippes-meter .fill {{ height: 8px; border-radius: 4px; background: {t['accent']}; }}
    .ippes-meter .figure {{ text-align: right; font-variant-numeric: tabular-nums; }}
    .ippes-ask {{ margin: .2rem 0 .2rem 1.1rem; }}
    .ippes-legend {{ display: flex; gap: 1.1rem; flex-wrap: wrap; color: {t['ink2']}; font-size: .88rem; margin: .2rem 0 .6rem; }}
    .ippes-legend i {{ display: inline-block; width: .8rem; height: .8rem; border-radius: 3px; margin-right: .35rem;
        vertical-align: -1px; }}
    </style>""")


def grade_label(grade: str) -> str:
    t = tokens()
    status = GRADE_STATUS[grade]
    words = {"full": "Fully met", "partial": "Partially met", "absent": "Not addressed"}[grade]
    return (f'<span class="ippes-grade" style="background:{t["tint"][status]};'
            f'box-shadow: inset 0 0 0 1px {STATUS[status]}">{GRADE_GLYPH[grade]} {words}</span>')


def risk_label(level: str) -> str:
    t = tokens()
    status = RISK_STATUS[level]
    glyph = {"low": "▽", "medium": "◆", "high": "▲"}[level]
    return (f'<span class="ippes-grade" style="background:{t["tint"][status]};'
            f'box-shadow: inset 0 0 0 1px {STATUS[status]}">{glyph} {level.capitalize()} risk</span>')


def figure_layout(fig: go.Figure, height: int, legend: bool = False) -> go.Figure:
    t = tokens()
    fig.update_layout(
        height=height, margin=dict(l=8, r=24, t=8, b=8),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Public Sans, system-ui, sans-serif", size=13, color=t["ink"]),
        hoverlabel=dict(bgcolor=t["surface"], bordercolor=t["rule"], font=dict(color=t["ink"])),
        showlegend=legend, legend=dict(orientation="h", y=1.08, x=0, font=dict(color=t["ink2"])),
        bargap=0.45,
    )
    fig.update_xaxes(gridcolor=t["grid"], zerolinecolor=t["axis"], linecolor=t["axis"],
                     tickfont=dict(color=t["ink2"]), title_font=dict(color=t["ink2"]))
    fig.update_yaxes(gridcolor=t["grid"], linecolor=t["axis"], tickfont=dict(color=t["ink"]), showgrid=False)
    return fig
