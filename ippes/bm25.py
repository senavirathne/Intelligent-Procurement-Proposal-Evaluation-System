"""Okapi BM25 over the passages of one bid."""
import math
from collections import Counter

from ippes.text import tokens


class BM25:
    """Scores texts for a query. Document frequencies come only from the texts given."""

    def __init__(self, texts: list[str], k1: float = 1.2, b: float = 0.75):
        self.k1, self.b = k1, b
        self.documents = [Counter(tokens(t)) for t in texts]
        self.lengths = [sum(d.values()) for d in self.documents]
        self.mean_length = sum(self.lengths) / max(len(self.lengths), 1) or 1
        self.document_frequency = Counter(term for d in self.documents for term in d)

    def idf(self, term: str) -> float:
        n, df = len(self.documents), self.document_frequency[term]
        return math.log(1 + (n - df + 0.5) / (df + 0.5))

    def scores(self, query: str) -> list[float]:
        terms = set(tokens(query))
        return [self._score(terms, doc, length) for doc, length in zip(self.documents, self.lengths)]

    def _score(self, terms: set[str], doc: Counter, length: int) -> float:
        total = 0.0
        norm = self.k1 * (1 - self.b + self.b * length / self.mean_length)
        for term in terms:
            tf = doc[term]
            if tf:
                total += self.idf(term) * tf * (self.k1 + 1) / (tf + norm)
        return total
