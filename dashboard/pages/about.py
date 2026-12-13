import streamlit as st

from dashboard import state, widgets
from ippes.case import ROOT
from ippes.llm import LLM_MODEL
from ippes.models import EMBEDDING_MODEL, RERANK_MODEL

FIGURES = ROOT / "coursework" / "figures"
REPOSITORY = "https://github.com/senavirathne/Intelligent-Procurement-Proposal-Evaluation-System"


def render() -> None:
    st.title("How it works")
    widgets.lede("The retrieval, grading and language-model steps behind each number, and how a real "
                 "procurement would host them.")
    st.subheader("Pipeline")
    figure = FIGURES / "architecture.svg"
    if figure.exists():
        st.image(str(figure), width="stretch")
    st.markdown(f"""
1. **Index each bid on its own.** Passages are scored with BM25 and embedded with `{EMBEDDING_MODEL}` into a
   Chroma collection per bid, so a search can never return another bidder's text.
2. **Retrieve evidence per requirement.** BM25, with the query expanded by the SKOS capability ontology, and dense
   similarity are fused by reciprocal rank. Cross-encoder re-ranking (`{RERANK_MODEL}`) was evaluated and left off
   because it hurt reworded queries.
3. **Grade with retrieval-augmented generation.** `{LLM_MODEL}` sees the requirement's conditions and the top six
   passages, and must quote each passage it relies on. A quote that is not in the cited passage earns nothing.
   Without a reply, the rule checks grade instead.
4. **Score.** Full support earns the requirement's weight, partial support half, nothing earns zero.
5. **Explain and check.** DeepSeek drafts clarification questions from one bidder's passages, an agent
   cross-checks claims with retrieval tools, and a committee briefing summarises the result.
""")
    st.subheader("Hosting and bid confidentiality")
    figure = FIGURES / "hosting.svg"
    if figure.exists():
        st.image(str(figure), width="stretch")
    st.markdown("""
- **This demonstration** runs on Hugging Face Spaces with a fictional case. Model outputs for the case are cached
  in the repository, so every number on screen can be reproduced offline.
- **Uploaded proposals** stay in the session's memory and are not written to disk or shared with other sessions.
- **A real procurement** should run inside the buyer's cloud tenancy: sign-in through the organisation's identity
  provider, bids in encrypted private storage, a vector database per tender with access checked on every query,
  and an audit log of every grade, model version and reviewer decision.
- **Language model.** DeepSeek's API is processed in China; under the GDPR that is a third-country transfer
  needing safeguards, and bidders' confidential terms should not leave the buyer's control. For real bids, host an
  open-weights model inside the same tenancy and send it only the passages of one bid at a time.
- **Fairness.** Weights are fixed before bids are opened, every vendor gets the same clarification standard, and
  no question to one vendor contains another vendor's text. The committee, not the software, decides the award.
""")
    st.subheader("Models and sources")
    st.markdown(f"Embeddings `{EMBEDDING_MODEL}`; re-ranker `{RERANK_MODEL}` (evaluated); LLM `{LLM_MODEL}` "
                f"({'live' if state.llm_live() else 'cached replies only'}). "
                f"[Source code and benchmark]({REPOSITORY}).")
