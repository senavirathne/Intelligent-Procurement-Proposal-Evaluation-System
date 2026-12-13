# Benchmark results

Embedding model `BAAI/bge-small-en-v1.5`, re-ranker `cross-encoder/ms-marco-MiniLM-L-6-v2`.

## Retrieval: Rubric wording (30 queries)

| Method | P@1 | P@3 | R@3 | R@5 | MRR | MAP | nDCG@3 | nDCG@5 | p (MAP vs BM25) |
|---|---|---|---|---|---|---|---|---|---|
| bm25 | 1.0000 | 0.3444 | 0.9500 | 0.9500 | 1.0000 | 0.9605 | 0.9616 | 0.9616 |  |
| bm25+concept | 1.0000 | 0.3444 | 0.9500 | 0.9500 | 1.0000 | 0.9605 | 0.9616 | 0.9616 | 1.0 |
| bm25+expansion | 1.0000 | 0.3556 | 0.9611 | 0.9611 | 1.0000 | 0.9662 | 0.9694 | 0.9694 | 1.0 |

## Retrieval: Reworded queries (60 queries)

| Method | P@1 | P@3 | R@3 | R@5 | MRR | MAP | nDCG@3 | nDCG@5 | p (MAP vs BM25) |
|---|---|---|---|---|---|---|---|---|---|
| bm25 | 0.5833 | 0.2833 | 0.7667 | 0.8444 | 0.7171 | 0.6945 | 0.6924 | 0.7268 |  |
| bm25+concept | 0.8833 | 0.3500 | 0.9556 | 0.9556 | 0.9361 | 0.8999 | 0.9181 | 0.9181 | 0.0001 |
| bm25+expansion | 1.0000 | 0.3556 | 0.9611 | 0.9667 | 1.0000 | 0.9685 | 0.9694 | 0.9724 | 0.0001 |

Not yet cached: dense, hybrid, hybrid+expansion, hybrid+expansion+rerank

## Grading against the reference

| Assessor | Accuracy | Macro F1 | Score MAE | Kendall tau |
|---|---|---|---|---|
| rules | 1.0000 | 1.0000 | 0.0 | 1.0 |

| Bid | Reference | rules |
|---|---|---|
| saffron | 96.0 | 96.0 |
| palmyra | 70.0 | 70.0 |
| ember | 28.5 | 28.5 |
