# Benchmark results

Embedding `BAAI/bge-small-en-v1.5`, re-ranker `cross-encoder/ms-marco-MiniLM-L-6-v2`, LLM `deepseek-flash`.

## Retrieval: Rubric wording (30 queries)

| Method | P@1 | P@3 | R@3 | R@5 | MRR | MAP | nDCG@3 | nDCG@5 | p vs BM25 | p vs hybrid+expansion |
|---|---|---|---|---|---|---|---|---|---|---|
| bm25 | 1.0000 | 0.3444 | 0.9500 | 0.9500 | 1.0000 | 0.9605 | 0.9616 | 0.9616 |  | 1.0 |
| bm25+concept | 1.0000 | 0.3444 | 0.9500 | 0.9500 | 1.0000 | 0.9605 | 0.9616 | 0.9616 | 1.0 | 1.0 |
| bm25+expansion | 1.0000 | 0.3556 | 0.9611 | 0.9611 | 1.0000 | 0.9662 | 0.9694 | 0.9694 | 1.0 | 0.4918 |
| dense | 0.8667 | 0.3333 | 0.9333 | 0.9500 | 0.9233 | 0.9219 | 0.9153 | 0.9232 | 0.126 | 0.126 |
| hybrid | 0.9333 | 0.3444 | 0.9500 | 0.9500 | 0.9667 | 0.9505 | 0.9483 | 0.9483 | 0.2471 | 0.5003 |
| hybrid+expansion | 0.9333 | 0.3556 | 0.9611 | 0.9611 | 0.9667 | 0.9553 | 0.9561 | 0.9561 | 1.0 |  |
| hybrid+expansion+rerank | 1.0000 | 0.3556 | 0.9611 | 0.9722 | 1.0000 | 0.9747 | 0.9694 | 0.9762 | 0.4918 | 0.4918 |

## Retrieval: Reworded queries (60 queries)

| Method | P@1 | P@3 | R@3 | R@5 | MRR | MAP | nDCG@3 | nDCG@5 | p vs BM25 | p vs hybrid+expansion |
|---|---|---|---|---|---|---|---|---|---|---|
| bm25 | 0.5833 | 0.2833 | 0.7667 | 0.8444 | 0.7171 | 0.6945 | 0.6924 | 0.7268 |  | 0.0001 |
| bm25+concept | 0.8833 | 0.3500 | 0.9556 | 0.9556 | 0.9361 | 0.8999 | 0.9181 | 0.9181 | 0.0001 | 0.0017 |
| bm25+expansion | 1.0000 | 0.3556 | 0.9611 | 0.9667 | 1.0000 | 0.9685 | 0.9694 | 0.9724 | 0.0001 | 0.3631 |
| dense | 0.8333 | 0.3444 | 0.9417 | 0.9639 | 0.9097 | 0.8864 | 0.8971 | 0.9073 | 0.0003 | 0.0004 |
| hybrid | 0.7333 | 0.3167 | 0.8583 | 0.9528 | 0.8342 | 0.8079 | 0.8054 | 0.8451 | 0.0001 | 0.0001 |
| hybrid+expansion | 0.9833 | 0.3611 | 0.9667 | 0.9750 | 0.9917 | 0.9728 | 0.9716 | 0.9760 | 0.0001 |  |
| hybrid+expansion+rerank | 0.7667 | 0.3500 | 0.9167 | 0.9722 | 0.8635 | 0.8529 | 0.8601 | 0.8843 | 0.0001 | 0.0003 |

Not yet cached: llm judge, agent

## Grading against the reference

| Assessor | Accuracy | Macro F1 | Score MAE | Kendall tau |
|---|---|---|---|---|
| rules | 1.0000 | 1.0000 | 0.0 | 1.0 |

## Clarifications

19 drafted (template: 19); risk high: 5, low: 4, medium: 10. 13 of 19 questions cite the bid's own passages; 0 name another bidder.

## Cross-check against known issues

| Source | Findings | Issues found | Recall | Findings matching an issue |
|---|---|---|---|---|
| agent | 0 | 0 / 15 | 0.0 | 0 |
| rules | 14 | 9 / 15 | 0.6 | 12 |

Agent runs: saffron unavailable (0 steps), palmyra unavailable (0 steps), ember unavailable (0 steps)

## Clarifications

19 drafted (template: 19); risk high: 5, low: 4, medium: 10. 13 of 19 questions cite the bid's own passages; 0 name another bidder.

## Cross-check against known issues

| Source | Findings | Issues found | Recall | Findings matching an issue |
|---|---|---|---|---|
| agent | 0 | 0 / 15 | 0.0 | 0 |
| rules | 14 | 9 / 15 | 0.6 | 12 |

Agent runs: saffron unavailable (0 steps), palmyra unavailable (0 steps), ember unavailable (0 steps)

| Bid | Reference | rules |
|---|---|---|
| saffron | 96.0 | 96.0 |
| palmyra | 70.0 | 70.0 |
| ember | 28.5 | 28.5 |
