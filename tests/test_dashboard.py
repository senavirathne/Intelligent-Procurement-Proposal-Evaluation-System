import pytest
from streamlit.testing.v1 import AppTest

PAGES = ["overview", "evidence", "compare", "clarifications", "crosscheck", "graph", "report", "evaluation",
         "documents", "about"]


def render_page(name):
    import importlib

    import streamlit as st
    st.session_state.setdefault("pages", {})
    importlib.import_module(f"dashboard.pages.{name}").render()


@pytest.mark.parametrize("name", PAGES)
def test_page_renders_without_errors(name):
    app = AppTest.from_function(render_page, args=(name,), default_timeout=120)

    app.run()

    assert not app.exception, app.exception


def test_evidence_page_follows_the_selected_cell():
    app = AppTest.from_function(render_page, args=("evidence",), default_timeout=120)
    app.session_state["selected_bid"] = "palmyra"
    app.session_state["selected_requirement"] = "C1"

    app.run()

    assert app.selectbox[0].value == "palmyra"
    assert app.selectbox[1].value == "C1"
    assert any("Firm, tax-inclusive rates" in str(e.value) for e in app.get("html"))
