# Report outline: Intelligent Procurement Proposal Evaluation System (IPPES)

Notes for writing the final report in your own words. Target 5,000–6,000 words excluding code, tables and
screenshots; Harvard referencing. Numbers come from `evaluation/results.json` (regenerate with
`python -m ippes.evaluate --write` after the DeepSeek run and update the tables marked **[after DeepSeek]**).

| Section | Words | Brief item / rubric criterion |
|---|---:|---|
| 1. Introduction and background | 550 | Understanding & background (10) |
| 2. Literature review | 1,200 | Understanding & background (10) |
| 3. The case: RFP and proposals | 400 | RFP & vendor proposals (10) |
| 4. Methodology and architecture | 1,000 | System design & architecture (15) |
| 5. Development phases | 700 | Implementation (20), report quality (5) |
| 6. Results, evaluation and discussion | 1,100 | Implementation (20), evaluation & testing (10) |
| 7. Security, fairness and deployment | 650 | Hosting & security (10) |
| 8. Conclusions and future work | 300 | – |
| Front matter: links (live app, GitHub, slides), abstract | 150 | Submission guidelines |

---

## 1. Introduction and background (≈550)

- Problem: committees read hundreds of pages; manual scoring is slow, inconsistent, open to bias.
  Public procurement ≈ 13% of GDP in OECD countries (OECD, 2025).
- Real-world signal: OECD.AI records Australia's Digital Transformation Agency using AI to support tender
  evaluation for Digital Marketplace Panel 2; the challenges listed there are information security and privacy,
  over-reliance on AI outputs, and probity. Use these as your own design constraints.
- Case chosen: CBSL tender for catering at the Centre for Banking Studies, Rajagiriya, 1 April 2024 to
  31 March 2025, ref. 09/04/017/2024/001 (Central Bank of Sri Lanka, 2024).
  - Why this case: concrete, checkable obligations (bid security LKR 50,000 to 30 April 2024; PHI licence valid
    at closing on 13 March 2024; one day's notice; invoices within a week).
  - Its selection clause names cost, quality and financial soundness without weights → weights are yours.
- Aim (one sentence) and objectives (retrieve evidence per requirement; grade full/partial/absent; rank;
  generate grounded clarifications; cross-check claims; dashboard; reproducible evaluation; hosting design).
- Scope boundary: the system ranks *documented compliance*; award decisions, price comparison, site
  inspection and authenticity checks stay with the committee.

## 2. Literature review (≈1,200)

Organise by the components you built; for each, say what the literature offers and which choice you made.

- **Lexical IR.** Probabilistic relevance framework, BM25 saturation and length normalisation
  (Robertson and Zaragoza, 2009); evaluation measures (Manning, Raghavan and Schütze, 2008).
- **Dense retrieval and sentence embeddings.** Bi-encoders (Reimers and Gurevych, 2019); DPR
  (Karpukhin et al., 2020); BGE family used here (Xiao et al., 2024). Domain shift: BEIR shows dense models do
  not always beat BM25 out of domain (Thakur et al., 2021) – links to your result that dense alone trails BM25
  on rubric wording.
- **Fusion and re-ranking.** RRF (Cormack, Clarke and Buettcher, 2009); cross-encoder re-ranking
  (Nogueira and Cho, 2019). Your finding: the MS MARCO cross-encoder hurt reworded queries.
- **Vector databases / ANN.** HNSW (Malkov and Yashunin, 2020); FAISS (Johnson, Douze and Jégou, 2021);
  Chroma as the store. Note exact vs approximate search at this scale.
- **Ontologies and knowledge graphs.** Ontology definition (Gruber, 1993); SKOS labels and relations
  (Miles and Bechhofer, 2009); knowledge graphs survey (Hogan et al., 2021). Query expansion from controlled
  vocabulary.
- **LLMs and RAG.** RAG (Lewis et al., 2020); survey (Gao et al., 2023); hallucination (Ji et al., 2023) →
  motivates quote verification; LLM-as-a-judge reliability (Zheng et al., 2023); RAG evaluation
  (Es et al., 2024). DeepSeek model family (DeepSeek-AI, 2024).
- **Agentic AI.** Reason-and-act tool use (Yao et al., 2023); tool learning (Schick et al., 2023).
- **Evaluation statistics.** nDCG (Järvelin and Kekäläinen, 2002); significance testing for IR
  (Smucker, Allan and Carterette, 2007); agreement (Cohen, 1960); rank correlation (Kendall, 1938).
- Close with the gap: few public, reproducible systems link requirement-level evidence, grades and vendor
  questions with an audit trail; none in a Sri Lankan public procurement context.

## 3. The case: RFP and proposals (≈400)

- Coursework RFP (`coursework/documents/tender-brief.pdf`, 7 pages): 12 numbered requirements in three
  categories – Eligibility E1–E4 (35 points), Service delivery S1–S4 (29), Commercial C1–C4 (36).
  Each requirement: tender clause and page, conditions ("checks"), weight. Table 1 = the weight table
  (copy from `coursework/documents/source-map.md`).
- Matters left to humans (from the source map): submission formalities, site inspection, performance
  security, buyer payment, menus, award discretion.
- Three fictional proposals, six pages and 18 passages each, deliberately varied:
  - Saffron Table – strong; one weakness (clearances shown at the gate, not sent in advance).
  - Palmyra Kitchens – mixed; qualified commitments (fuel surcharge rider vs fixed rates; guarantee expiring
    15 April; expired PHI certificate; two audited years only).
  - Ember & Grain – weak; six requirements unaddressed (no guarantee, no audited accounts, no PHI licence…).
- Reference judgments (`evaluation/judgments.json`): grade + relevant passages + rationale for all 36 pairs.
- Be explicit that the same author wrote bids and judgments → the benchmark is a development set (limitation).

## 4. Methodology and architecture (≈1,000)

Figure 1: `coursework/figures/architecture.png`.

- Unit of retrieval: a passage within one bid, addressed by bid, page and passage id.
- Isolation: BM25 statistics and a Chroma collection *per bid*; no query crosses bids (confidentiality and
  correctness: one vendor's certificate cannot support another).
- Retrieval pipeline (deployed `hybrid+expansion`):
  - Query = requirement title + description; lexical query expanded with the SKOS labels of the mapped
    capability (`data/ontology.ttl`, 19 capabilities, 4 categories, `ippes:assessedBy` mapping).
  - BM25 (k1 = 1.2, b = 0.75) + dense bge-small top-10 → reciprocal rank fusion (k = 60).
  - Re-ranking with ms-marco-MiniLM-L-6-v2 implemented and evaluated, not deployed (see §6).
- Grading:
  - DeepSeek RAG judge (`deepseek-flash`, thinking disabled, temperature 0, JSON output) sees the top 6
    passages and the requirement's conditions; returns met / contradicted / not_met with an exact quote.
  - Grounding check: a citation counts only if its passage was retrieved for this bid *and* contains the quote.
  - Aggregation: no condition met → not addressed; all met and nothing contradicted → fully met; else partial.
  - Rule checks (regular expressions in `data/rubric.json`) as transparent baseline and fallback.
- Scoring: full = weight, partial = half, absent = 0; competition ranking for ties.
- Gaps, risks, clarifications: per finding, one bid's passages only; questions naming another bidder or citing
  unknown passages are removed; template fallback.
- Agentic cross-check: bounded tool-calling loop (search_bid, get_assessment, record_finding), ≤14 calls;
  findings must cite passages of the bid under review; full trace kept.
- Knowledge graph: requirements, capabilities, categories, bids, passages; evidence edges carry the grade;
  RDF export.
- Reproducibility: every model output cached by SHA-256 of the request (`data/model-cache`); CI precompute.
- Design choices to justify: why per-bid indexes, why RRF over score averaging, why quote verification,
  why rules remain (auditability), why cache.

## 5. Development phases (≈700, with screenshots)

Use the git history as evidence (`git log --oneline`).

1. Browser prototype (JavaScript: BM25, alias "concept" vectors, rule checks) – shows the baseline idea.
2. Python port with tests that reproduced the prototype's benchmark exactly (P@3 0.3444, MAP 0.9605;
   scores 96 / 70 / 28.5) → safe base for change. Mention test-first development (138 tests).
3. Ontology, dense retrieval, Chroma, fusion, re-ranking; model cache and GitHub Actions precompute
   (the workspace had no model access; CI computed embeddings).
   - Bug found by CI: a metadata-filtered HNSW query returned fewer than 18 passages → one collection per bid.
4. LLM layer: judge, clarifications, agent, briefing; fake chat model in tests.
5. Dashboard: overview ledger, evidence, compare, clarifications, cross-check, graph, briefing, evaluation,
   documents/import. Screenshots: `coursework/figures/screenshots/*.png` (Figures 3–10).
6. Deployment: Docker image for Hugging Face Spaces, deploy workflow.

## 6. Results, evaluation and discussion (≈1,100)

### 6.1 Protocol
- 36 bid–requirement pairs; 30 have relevant passages (retrieval queries); 6 empty (grading only).
- Two query settings: rubric wording (30) and committee-style rewordings (60, `evaluation/query_variants.json`).
- Measures: P@1, P@3, R@3, R@5, MRR, MAP, nDCG@3/5; paired randomisation test (10,000 sign flips) on per-query
  AP; grading accuracy, macro F1, confusion matrix, score MAE, Kendall's tau; Cohen's kappa rules vs LLM;
  cross-check recall of 15 authored known issues; clarification checks.

### 6.2 Retrieval (Table 2, Figure 2 = dashboard Evaluation dumbbell)

Rubric wording (30 queries):

| Method | P@1 | P@3 | R@3 | MRR | MAP | nDCG@3 | p vs BM25 |
|---|---|---|---|---|---|---|---|
| BM25 | 1.000 | 0.344 | 0.950 | 1.000 | 0.9605 | 0.9616 | – |
| BM25 + concept (prototype hybrid) | 1.000 | 0.344 | 0.950 | 1.000 | 0.9605 | 0.9616 | 1.00 |
| BM25 + ontology expansion | 1.000 | 0.356 | 0.961 | 1.000 | 0.9662 | 0.9694 | 1.00 |
| Dense (bge-small) | 0.867 | 0.333 | 0.933 | 0.923 | 0.9219 | 0.9153 | 0.13 |
| Hybrid (BM25 + dense, RRF) | 0.933 | 0.344 | 0.950 | 0.967 | 0.9505 | 0.9483 | 0.25 |
| Hybrid + expansion (deployed) | 0.933 | 0.356 | 0.961 | 0.967 | 0.9553 | 0.9561 | 1.00 |
| Hybrid + expansion + re-rank | 1.000 | 0.356 | 0.961 | 1.000 | 0.9747 | 0.9694 | 0.49 |

Reworded queries (60):

| Method | P@1 | R@3 | MRR | MAP | nDCG@3 | p vs BM25 | p vs deployed |
|---|---|---|---|---|---|---|---|
| BM25 | 0.583 | 0.767 | 0.717 | 0.6945 | 0.6924 | – | 0.0001 |
| BM25 + concept | 0.883 | 0.956 | 0.936 | 0.8999 | 0.9181 | 0.0001 | 0.0017 |
| BM25 + ontology expansion | 1.000 | 0.961 | 1.000 | 0.9685 | 0.9694 | 0.0001 | 0.36 |
| Dense | 0.833 | 0.942 | 0.910 | 0.8864 | 0.8971 | 0.0003 | 0.0004 |
| Hybrid | 0.733 | 0.858 | 0.834 | 0.8079 | 0.8054 | 0.0001 | 0.0001 |
| Hybrid + expansion (deployed) | 0.983 | 0.967 | 0.992 | 0.9728 | 0.9716 | 0.0001 | – |
| Hybrid + expansion + re-rank | 0.767 | 0.917 | 0.864 | 0.8529 | 0.8601 | 0.0001 | 0.0003 |

Points to discuss:
- Ceiling effect on rubric wording (P@1 = 1 for BM25; differences not significant) – rubric and bids share
  vocabulary because one author wrote both.
- Rewording separates methods: BM25 collapses (MAP 0.69); ontology expansion recovers (0.97, p = 0.0001);
  dense alone 0.89; RRF of *unexpanded* BM25 with dense is worse than dense alone (0.81) – fusion inherits the
  weak list.
- Re-ranker helps rubric wording slightly (0.975, n.s.) but hurts rewordings (0.853, p = 0.0003 vs deployed):
  14 of 60 queries worse, 3 better; e.g. "heated serving trays plus takeaway packs for tea breaks" pulls the
  refreshment-logistics passage above the buffet commitment → MS MARCO domain mismatch (Thakur et al., 2021).
  Decision: deploy hybrid + expansion; keep re-ranking optional.
- Remaining misses: C1 price passages (refreshment prices, worked order) rank low – relevance judged broadly.
- P@3 ceiling ≈ 0.39 because most queries have one relevant passage.

### 6.3 Grading (Table 3) **[after DeepSeek]**

| Assessor | Accuracy | Macro F1 | Score MAE | Kendall tau |
|---|---|---|---|---|
| Rule checks | 1.000 | 1.000 | 0.0 | 1.0 |
| DeepSeek judge | … | … | … | … |

- Rules = 100% on the development set *because they were tuned on it* (circular; say so plainly).
- For the judge report: accuracy, confusion matrix, ungrounded citations rejected, fallbacks, kappa with rules,
  and the disagreements table from `evaluation/results.md` – discuss each disagreement (who is right?).
- Scores: reference 96 / 70 / 28.5; ranking order agreement.

### 6.4 Clarifications and cross-check

- Clarifications: 19 drafted (13 partial + 6 absent); automatic checks: 0 questions name another bidder;
  questions citing the bid's own passages (13/19 with templates) **[update after DeepSeek]**.
- Expert validation protocol: `evaluation/clarification_review.csv` – two reviewers rate factual support,
  specificity, neutrality, answerability (1–5); report mean and agreement. (Do this yourself; it is your
  evidence for brief item 8.)
- Cross-check recall of 15 known issues: rule baseline 8/15 (0.53); agent **[after DeepSeek]**.
  Rule baseline misses: one institutional client, CBS crockery, trading name on van, buffet excluded, unequal
  lunch prices, price outlier, monthly invoice – i.e. gaps and cross-bid comparisons the agent is meant to find.

### 6.5 Threats to validity
- Small, self-authored collection; reworded queries also self-authored; rules tuned on the same data.
- LLM outputs pinned by cache; model version drift (`deepseek-flash` is a moving alias – record the date).
- Known-issue matching by passage overlap is lenient.

## 7. Security, fairness and deployment (≈650)

Figure: `coursework/figures/hosting.png`.

- Public demo (Hugging Face Spaces): synthetic bids only; cached LLM replies; live LLM off by default
  (`IPPES_LIVE_LLM=0`); uploads held in session memory, capped at three; no third-party fonts or scripts
  (self-hosted Public Sans and vis-network, verified by logging browser requests).
- Production proposal: in-region tenancy; SSO + MFA; per-tender roles; encrypted document store with
  customer-managed keys; per-tender, per-bidder vector collections; metadata DB; LLM gateway sending one bid's
  passages per request; append-only audit log (model and rubric versions, prompt digests, overrides);
  retention covering embeddings and caches.
- Model hosting: open-weights model inside the tenancy for real bids; external API only for synthetic or
  consented data.
- Law: GDPR principles and security (arts. 5, 25, 32) and international transfers (Chapter V, arts. 44–49)
  (European Parliament and Council, 2016). For a Sri Lankan buyer: Personal Data Protection Act No. 9 of 2022,
  cross-border data flow in section 26 (replaced by the Amendment Act No. 22 of 2025) – check the current text.
  Bids also carry commercially confidential terms beyond personal data.
- Fairness: weights fixed before opening; same clarification standard for all; no cross-vendor text in
  questions (tested); rules + LLM disagreement as a review trigger; human decision; vocabulary bias (bidders
  using the tender's wording score better on BM25 – mitigated by expansion and dense retrieval).

## 8. Conclusions and future work (≈300)

- What worked: per-bid isolation, ontology expansion, quote-verified grading, reproducible cache.
- What did not: re-ranker out of domain; dense alone below BM25 on formal wording.
- Next: an independent, sealed test set of real (authorised) bids; second annotator and inter-rater agreement;
  Sinhala and Tamil proposals (multilingual embeddings); OCR for scanned annexes; table extraction for price
  schedules; local open-weights LLM; user study with procurement officers.

---

## Figures and tables checklist

| # | File | Use in |
|---|---|---|
| Fig 1 | `coursework/figures/architecture.png` | §4 |
| Fig 2 | `coursework/figures/screenshots/evaluation.png` (dumbbell) | §6.2 |
| Fig 3 | `coursework/figures/screenshots/overview.png` | §5 |
| Fig 4 | `coursework/figures/screenshots/evidence-palmyra-c1.png` | §5, §6 |
| Fig 5 | `coursework/figures/screenshots/compare.png` | §5 |
| Fig 6 | `coursework/figures/screenshots/clarifications.png` | §5, §6.4 |
| Fig 7 | `coursework/figures/screenshots/cross-check.png` | §5, §6.4 |
| Fig 8 | `coursework/figures/screenshots/knowledge-graph.png` | §5 |
| Fig 9 | `coursework/figures/screenshots/briefing.png` | §5 |
| Fig 10 | `coursework/figures/hosting.png` | §7 |

Retake the screenshots after the DeepSeek run so they show judge summaries, drafted questions and agent
traces: `streamlit run app.py` then `python tools/screenshots.py`.

## References (Harvard)

Central Bank of Sri Lanka (2024) *Tender for the provision of catering services to the Centre for Banking Studies*. Ref. 09/04/017/2024/001. Available at: https://www.cbsl.gov.lk/sites/default/files/cbslweb_documents/about/tender_sec_20240225_providing_of_catering_services_to_centre_for_banking_studies_central_bank_of_sri_lanka_e.pdf (Accessed: [date]).

Cohen, J. (1960) 'A coefficient of agreement for nominal scales', *Educational and Psychological Measurement*, 20(1), pp. 37–46.

Cormack, G.V., Clarke, C.L.A. and Buettcher, S. (2009) 'Reciprocal rank fusion outperforms Condorcet and individual rank learning methods', *Proceedings of SIGIR '09*, pp. 758–759.

DeepSeek-AI (2024) *DeepSeek-V3 technical report*. arXiv:2412.19437.

Es, S., James, J., Espinosa Anke, L. and Schockaert, S. (2024) 'RAGAs: automated evaluation of retrieval augmented generation', *Proceedings of EACL 2024: System Demonstrations*, pp. 150–158. doi:10.18653/v1/2024.eacl-demo.16.

European Parliament and Council (2016) *Regulation (EU) 2016/679 (General Data Protection Regulation)*. Official Journal of the European Union, L119, pp. 1–88.

Gao, Y. et al. (2023) *Retrieval-augmented generation for large language models: a survey*. arXiv:2312.10997.

Gruber, T.R. (1993) 'A translation approach to portable ontology specifications', *Knowledge Acquisition*, 5(2), pp. 199–220.

Hogan, A. et al. (2021) 'Knowledge graphs', *ACM Computing Surveys*, 54(4), article 71.

Järvelin, K. and Kekäläinen, J. (2002) 'Cumulated gain-based evaluation of IR techniques', *ACM Transactions on Information Systems*, 20(4), pp. 422–446.

Ji, Z. et al. (2023) 'Survey of hallucination in natural language generation', *ACM Computing Surveys*, 55(12), article 248.

Johnson, J., Douze, M. and Jégou, H. (2021) 'Billion-scale similarity search with GPUs', *IEEE Transactions on Big Data*, 7(3), pp. 535–547.

Karpukhin, V. et al. (2020) 'Dense passage retrieval for open-domain question answering', *Proceedings of EMNLP 2020*, pp. 6769–6781.

Kendall, M.G. (1938) 'A new measure of rank correlation', *Biometrika*, 30(1/2), pp. 81–93.

Lewis, P. et al. (2020) 'Retrieval-augmented generation for knowledge-intensive NLP tasks', *Advances in Neural Information Processing Systems*, 33, pp. 9459–9474.

Malkov, Y.A. and Yashunin, D.A. (2020) 'Efficient and robust approximate nearest neighbor search using hierarchical navigable small world graphs', *IEEE Transactions on Pattern Analysis and Machine Intelligence*, 42(4), pp. 824–836.

Manning, C.D., Raghavan, P. and Schütze, H. (2008) *Introduction to information retrieval*. Cambridge: Cambridge University Press.

Miles, A. and Bechhofer, S. (2009) *SKOS Simple Knowledge Organization System reference*. W3C Recommendation. Available at: https://www.w3.org/TR/skos-reference/.

Nogueira, R. and Cho, K. (2019) *Passage re-ranking with BERT*. arXiv:1901.04085.

OECD (2025) *Governing with artificial intelligence*, chapter 'AI in public procurement'. Paris: OECD Publishing.

Parliament of the Democratic Socialist Republic of Sri Lanka (2022) *Personal Data Protection Act, No. 9 of 2022*. Colombo: Department of Government Printing.

Reimers, N. and Gurevych, I. (2019) 'Sentence-BERT: sentence embeddings using Siamese BERT-networks', *Proceedings of EMNLP-IJCNLP 2019*, pp. 3982–3992.

Robertson, S. and Zaragoza, H. (2009) 'The probabilistic relevance framework: BM25 and beyond', *Foundations and Trends in Information Retrieval*, 3(4), pp. 333–389.

Schick, T. et al. (2023) 'Toolformer: language models can teach themselves to use tools', *Advances in Neural Information Processing Systems*, 36.

Smucker, M.D., Allan, J. and Carterette, B. (2007) 'A comparison of statistical significance tests for information retrieval evaluation', *Proceedings of CIKM '07*, pp. 623–632.

Thakur, N. et al. (2021) 'BEIR: a heterogeneous benchmark for zero-shot evaluation of information retrieval models', *NeurIPS Datasets and Benchmarks Track*.

Xiao, S., Liu, Z., Zhang, P., Muennighoff, N., Lian, D. and Nie, J.-Y. (2024) 'C-Pack: packed resources for general Chinese embeddings', *Proceedings of SIGIR '24*. doi:10.1145/3626772.3657878.

Yao, S. et al. (2023) 'ReAct: synergizing reasoning and acting in language models', *Proceedings of ICLR 2023*.

Zheng, L. et al. (2023) 'Judging LLM-as-a-judge with MT-Bench and Chatbot Arena', *Advances in Neural Information Processing Systems*, 36 (Datasets and Benchmarks Track).

Check page numbers and access dates against the publisher pages before submitting.
