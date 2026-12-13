---
title: IPPES catering tender evaluation
emoji: ✅
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 8501
pinned: false
short_description: Evidence-led evaluation of catering proposals for a CBSL tender
---

# Intelligent Procurement Proposal Evaluation System (IPPES)

MSc Information Retrieval coursework. The system retrieves evidence for each requirement of a Request for
Proposal from each vendor proposal, grades compliance, ranks the proposals, drafts clarification questions,
cross-checks vendor claims with an LLM agent and shows the results in a Streamlit dashboard.

The case adapts the Central Bank of Sri Lanka's 2024 tender for catering at the Centre for Banking Studies
(ref. 09/04/017/2024/001). The three vendor proposals are fictional.

## How it works

| Stage | Implementation |
|---|---|
| Lexical retrieval | Okapi BM25 per bid (`ippes/bm25.py`), query expanded with labels from a SKOS ontology (`data/ontology.ttl`) |
| Dense retrieval | `BAAI/bge-small-en-v1.5` embeddings in one Chroma collection per bid (`ippes/vectorstore.py`) |
| Fusion and re-ranking | Reciprocal rank fusion; cross-encoder `ms-marco-MiniLM-L-6-v2` evaluated as an option (`ippes/retrieval.py`) |
| Grading | DeepSeek RAG judge with quote-checked citations, falling back to rule checks (`ippes/judge.py`, `ippes/rules.py`) |
| Gaps and clarifications | DeepSeek drafts from one bid's passages only, template fallback (`ippes/clarify.py`) |
| Agentic cross-check | DeepSeek tool-calling agent over search and assessment tools (`ippes/agent.py`) |
| Knowledge graph | NetworkX graph and RDF export of requirements, capabilities, bids and evidence (`ippes/graph.py`) |
| Committee briefing | DeepSeek summary with every citation verified (`ippes/report.py`) |

Every model output that affects a score is cached by request digest in `data/model-cache/`, so the benchmark
and the dashboard replay offline and reproduce exactly.

## Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt      # or requirements-dev.txt to skip the neural model stack
streamlit run app.py
```

| Command | Purpose |
|---|---|
| `python -m pytest` | Test suite |
| `python -m ippes.evaluate` | Print the benchmark from cached model outputs |
| `python -m ippes.evaluate --write` | Update `evaluation/results.json`, `results.md` and the review sheets |
| `python -m ippes.precompute` | Run the models and DeepSeek (needs `DEEPSEEK_API_KEY`) and fill the cache |

Environment variables: `DEEPSEEK_API_KEY` enables live LLM calls; `DEEPSEEK_MODEL` overrides `deepseek-flash`;
`IPPES_LIVE_LLM=0` keeps the dashboard on cached replies even when a key is set.

## Continuous integration and deployment

- `test.yml` runs the tests on every push.
- `precompute.yml` runs the models (and DeepSeek when the `DEEPSEEK_API_KEY` secret exists) and commits the
  cache and benchmark results back to the branch.
- `deploy.yml` publishes `main` to a Hugging Face Space when the repository variable `HF_SPACE` and the secret
  `HF_TOKEN` are set. The Space image (`Dockerfile`) serves cached replies only unless `IPPES_LIVE_LLM` is set to 1.

## Repository layout

```
ippes/            retrieval, grading, LLM, agent, graph and evaluation code
dashboard/        Streamlit pages and theme
app.py            dashboard entry point
data/             rubric, bids, ontology and cached model outputs
evaluation/       reference judgments, query variants, known issues and results
coursework/       case documents, report outline, figures and slide outline
tests/            pytest suite
```

## Sources and licences

Central Bank of Sri Lanka (2024) *Tender for the provision of catering services to the Centre for Banking
Studies*. Public Sans is licensed under the SIL Open Font License; vis-network under Apache-2.0 or MIT.
