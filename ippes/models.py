"""Neural model calls behind a persistent cache.

Every model output that can change a ranking or a grade is stored under a digest of
its request in data/model-cache/. Evaluations replay the cache offline; a cache miss
loads the model, which needs network access to Hugging Face the first time.
"""
from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from pathlib import Path

import numpy as np

from ippes.case import DATA

CACHE_DIR = DATA / "model-cache"
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class ModelUnavailable(RuntimeError):
    """A model output is not cached and the model cannot be loaded here."""


def digest(*parts) -> str:
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()[:32]


class JsonCache:
    """A JSON object of request digests to outputs. path=None keeps it in memory."""

    def __init__(self, path: Path | None):
        self.path = path
        self.entries = json.loads(path.read_text(encoding="utf-8")) if path and path.exists() else {}
        self.dirty = False

    def get(self, key: str):
        return self.entries.get(key)

    def put(self, key: str, value) -> None:
        self.entries[key] = value
        self.dirty = True

    def save(self) -> None:
        if self.path and self.dirty:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(self.entries, indent=0, sort_keys=True) + "\n", encoding="utf-8")
            self.dirty = False


class _CachedModel:
    def __init__(self, model_name: str, cache: JsonCache, loader: Callable | None):
        self.model_name, self.cache, self.loader = model_name, cache, loader
        self._model = None

    def model(self):
        if self._model is None:
            if self.loader is None:
                raise ModelUnavailable(f"{self.model_name} output is not cached and no model loader is set")
            self._model = self.loader(self.model_name)
        return self._model


class Embedder(_CachedModel):
    """Unit-length sentence embeddings. Queries get bge's retrieval instruction."""

    QUERY_INSTRUCTION = "Represent this sentence for searching relevant passages: "

    def embed(self, texts: list[str], kind: str) -> np.ndarray:
        keys = [digest(self.model_name, kind, t) for t in texts]
        missing = [i for i, k in enumerate(keys) if self.cache.get(k) is None]
        if missing:
            prefix = self.QUERY_INSTRUCTION if kind == "query" else ""
            vectors = self.model().encode([prefix + texts[i] for i in missing], normalize_embeddings=True)
            for i, vector in zip(missing, vectors):
                self.cache.put(keys[i], [round(float(x), 6) for x in vector])
        return np.array([self.cache.get(k) for k in keys], dtype=float)


class Reranker(_CachedModel):
    """Cross-encoder relevance scores for query-passage pairs."""

    def scores(self, query: str, texts: list[str]) -> list[float]:
        keys = [digest(self.model_name, query, t) for t in texts]
        missing = [i for i, k in enumerate(keys) if self.cache.get(k) is None]
        if missing:
            predicted = self.model().predict([(query, texts[i]) for i in missing])
            for i, score in zip(missing, predicted):
                self.cache.put(keys[i], round(float(score), 6))
        return [self.cache.get(k) for k in keys]


def load_sentence_transformer(name: str):
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError as error:
        raise ModelUnavailable("Install sentence-transformers to compute new embeddings") from error
    return SentenceTransformer(name, device="cpu")


def load_cross_encoder(name: str):
    try:
        from sentence_transformers import CrossEncoder
    except ImportError as error:
        raise ModelUnavailable("Install sentence-transformers to compute new re-ranking scores") from error
    return CrossEncoder(name, device="cpu")


def default_embedder(cache_dir: Path = CACHE_DIR, live: bool = True) -> Embedder:
    return Embedder(EMBEDDING_MODEL, JsonCache(cache_dir / "embeddings.json"),
                    load_sentence_transformer if live else None)


def default_reranker(cache_dir: Path = CACHE_DIR, live: bool = True) -> Reranker:
    return Reranker(RERANK_MODEL, JsonCache(cache_dir / "rerank.json"), load_cross_encoder if live else None)
