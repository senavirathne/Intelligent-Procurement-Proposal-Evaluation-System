# Presentation outline (10 minutes + 5 minutes Q&A)

Notes for building your own slides and script. Times are cumulative targets.

| # | Time | Slide | Show | Points to make |
|---|---|---|---|---|
| 1 | 0:00 | Title | System name, case, live link, GitHub | One sentence: evidence-led evaluation of catering proposals for a CBSL tender. |
| 2 | 0:30 | The problem | One Palmyra example: fixed rates on p.5, fuel surcharge on p.6 | Committees must find the passage that decides a grade; one clause can change the price for a year. |
| 3 | 1:15 | Case and rubric | Weight table (E 35, S 29, C 36) | Historical CBSL tender, fictional bids; weights are yours because the tender gives none. |
| 4 | 2:00 | Architecture | `figures/architecture.png` | Per-bid indexes; hybrid retrieval with ontology expansion; DeepSeek judge with quote checks; explanation layer; model cache. |
| 5 | 3:00 | Retrieval result | Dumbbell from the Evaluation page | BM25 is near-perfect on rubric wording (shared vocabulary); rewording drops BM25 to 0.69 MAP; expansion recovers 0.97; re-ranker hurts rewordings, so it is off. |
| 6 | 4:00 | Grounded grading | Evidence page, Palmyra C1 | A citation counts only if the quote is in a retrieved passage of that bid; the surcharge rider caps C1 at half. |
| 7 | 5:00 | Live demo | Dashboard | See the script below. |
| 8 | 7:30 | Evaluation | Grading table, cross-check recall | Rules 100% on a set they were tuned on (say so); judge accuracy and kappa; agent vs rule recall of 15 known issues. |
| 9 | 8:30 | Security and hosting | `figures/hosting.png` | Public demo uses synthetic data and cached replies; real bids need an in-tenancy model, per-tender isolation, audit log; GDPR transfers and Sri Lanka PDPA section 26. |
| 10 | 9:15 | Limits and next steps | Bullet list | Self-authored data; sealed test set; second annotator; Sinhala and Tamil; OCR and tables. |
| – | 10:00 | Close | Links | Invite questions. |

## Demo script (2:30)

1. Overview: standings and the compliance ledger; point at Palmyra's row of ½ marks.
2. Click Palmyra × C1 in the ledger → Evidence: highlighted quote on p.5, red-edged qualifying passage on p.6,
   drafted clarification.
3. Compare: Saffron vs Palmyra; the gap comes from C1, E4 and E2.
4. Clarifications: filter to high risk; show that each question cites only that bidder's passages.
5. Cross-check: open the agent trace for Ember; the price outlier finding.
6. Knowledge graph: filter to one bidder; dashed red gap edges.
7. Documents: upload a short TXT proposal and show it ranked (if live LLM is off, say the rules graded it).

Have screenshots ready in case the Space is asleep (first load can take a minute).

## Likely questions and the facts to answer them

- *Why not just ask an LLM to score the bids?* No traceable evidence; hallucination; the quote check rejects
  unsupported citations (report the number rejected).
- *Your rules score 100%: isn't that overfitting?* Yes on this set; they were tuned on it. They are a
  transparent baseline and fallback, not the claim.
- *Why did the re-ranker get worse?* MS MARCO training domain; surface topic matching on reworded queries
  (14 worse, 3 better); significant at p = 0.0003.
- *Why one collection per bid?* Confidentiality and correctness; also fixed a filtered-HNSW bug found in CI.
- *How is the ontology used?* Query expansion, concept tagging, capability map, graph; 12 scored + 7
  additional capabilities in SKOS.
- *Is DeepSeek appropriate for real bids?* Not with the public API (third-country transfer, confidential terms);
  host an open-weights model in the buyer's tenancy.
- *How would you evaluate the clarification questions?* Two experts rate support, specificity, neutrality and
  answerability in `evaluation/clarification_review.csv`; report agreement.
- *Can a vendor game the system?* Keyword stuffing helps BM25; dense + quote verification + human review limit
  it; the judge needs an exact committing quote.
- *Reproducibility?* Model outputs cached by request digest; `python -m ippes.evaluate --check` reproduces the
  results file.
