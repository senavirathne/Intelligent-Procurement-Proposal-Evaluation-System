"""The evaluation shown to each session.

The case evaluation is computed once per server and shared; it only contains the public,
fictional case. Imported bids live in the session that imported them and are never shared.
"""
from __future__ import annotations

import json
import os
from functools import cache

import streamlit as st

from ippes.case import ROOT, load_case
from ippes.ontology import Ontology
from ippes.pipeline import Evaluation, Evaluator, Models

MAX_IMPORTS = 3


@st.cache_resource(show_spinner="Preparing the evaluation…")
def _shared() -> tuple[Ontology, Evaluator, Evaluation]:
    ontology = Ontology.load()
    models = Models.default(live=True)
    if os.environ.get("IPPES_LIVE_LLM", "1") == "0":
        models.chat.client = None
    evaluator = Evaluator(ontology, models, namespace="app")
    return ontology, evaluator, evaluator.evaluate(load_case())


def ontology() -> Ontology:
    return _shared()[0]


def evaluator() -> Evaluator:
    return _shared()[1]


def evaluation() -> Evaluation:
    return st.session_state.get("evaluation") or _shared()[2]


def set_evaluation(updated: Evaluation) -> None:
    st.session_state["evaluation"] = updated


def llm_live() -> bool:
    return evaluator().models.chat.live


def imported_ids() -> list[str]:
    base = {b.id for b in _shared()[2].case.bids}
    return [b.id for b in evaluation().case.bids if b.id not in base]


def remove_import(bid_id: str) -> None:
    current = evaluation()
    evaluator().pipeline.store.remove(bid_id)
    rest = [b for b in current.case.bids if b.id != bid_id]
    shared = _shared()[2]
    updated = shared
    for bid in rest:
        if bid.id not in {b.id for b in shared.case.bids}:
            updated = evaluator().add_bid(updated, bid)
    set_evaluation(updated)


def bid_order(bid_id: str) -> int:
    """Case order, which fixes each bid's identity colour."""
    return [b.id for b in evaluation().case.bids].index(bid_id)


def select(bid_id: str | None = None, requirement_id: str | None = None) -> None:
    if bid_id:
        st.session_state["selected_bid"] = bid_id
    if requirement_id:
        st.session_state["selected_requirement"] = requirement_id


@cache
def benchmark() -> dict | None:
    path = ROOT / "evaluation" / "results.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def assessor_note(current: Evaluation) -> str:
    assessors = {f.assessor for r in current.results for f in r.findings}
    if assessors == {"llm"}:
        return "Grades come from the DeepSeek judge, checked against the cited passages."
    if "llm" in assessors:
        return "Grades come from the DeepSeek judge; where no reply was available the rule checks graded instead."
    return "Grades come from the rule checks. Add a DeepSeek key to grade with the LLM judge."
