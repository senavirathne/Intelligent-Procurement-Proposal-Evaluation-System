"""Deterministic stand-ins for the neural models, for tests that run offline."""
import hashlib

import numpy as np

from ippes.models import Embedder, JsonCache, Reranker
from ippes.text import tokens


class FakeSentenceModel:
    """Hashed bag-of-words vectors, so texts sharing words are similar."""

    def __init__(self, calls: list | None = None, dimension: int = 64):
        self.calls = calls if calls is not None else []
        self.dimension = dimension

    def encode(self, texts, normalize_embeddings=True):
        self.calls.append(list(texts))
        vectors = np.zeros((len(texts), self.dimension))
        for row, text in enumerate(texts):
            for token in tokens(text):
                vectors[row, int(hashlib.md5(token.encode()).hexdigest(), 16) % self.dimension] += 1
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        return vectors / np.where(norms == 0, 1, norms)


class FakeCrossEncoder:
    """Scores a pair by the number of shared words."""

    def __init__(self, calls: list | None = None):
        self.calls = calls if calls is not None else []

    def predict(self, pairs):
        self.calls.append(list(pairs))
        return np.array([float(len(set(tokens(q)) & set(tokens(p)))) for q, p in pairs])


def fake_embedder(tmp_path=None) -> Embedder:
    cache = JsonCache(tmp_path / "embeddings.json") if tmp_path else JsonCache(None)
    return Embedder("fake-embedder", cache, loader=lambda name: FakeSentenceModel())


def fake_reranker(tmp_path=None) -> Reranker:
    cache = JsonCache(tmp_path / "rerank.json") if tmp_path else JsonCache(None)
    return Reranker("fake-reranker", cache, loader=lambda name: FakeCrossEncoder())
