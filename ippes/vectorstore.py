"""Passage embeddings in a Chroma collection. Every search is filtered to one bid."""
from __future__ import annotations

import chromadb
from chromadb.config import Settings

from ippes.case import Bid
from ippes.models import Embedder

_CLIENT = None


def _client():
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = chromadb.EphemeralClient(Settings(anonymized_telemetry=False))
    return _CLIENT


class VectorStore:
    def __init__(self, embedder: Embedder, collection: str = "passages"):
        self.embedder = embedder
        self.collection = _client().get_or_create_collection(
            collection, metadata={"hnsw:space": "cosine"}, embedding_function=None)

    def add(self, bid: Bid) -> None:
        vectors = self.embedder.embed([p.text for p in bid.passages], "passage")
        self.collection.upsert(
            ids=[f"{bid.id}/{p.id}" for p in bid.passages],
            embeddings=vectors.tolist(),
            metadatas=[{"bid_id": bid.id, "passage_id": p.id, "page": p.page} for p in bid.passages],
            documents=[p.text for p in bid.passages],
        )

    def similarities(self, bid_id: str, query: str) -> dict[str, float]:
        """Cosine similarity of the query to every passage of one bid."""
        size = len(self.collection.get(where={"bid_id": bid_id}, include=[])["ids"])
        if not size:
            return {}
        vector = self.embedder.embed([query], "query")[0]
        result = self.collection.query(
            query_embeddings=[vector.tolist()], n_results=size, where={"bid_id": bid_id},
            include=["distances", "metadatas"])
        return {m["passage_id"]: 1 - d for m, d in zip(result["metadatas"][0], result["distances"][0])}

    def remove(self, bid_id: str) -> None:
        self.collection.delete(where={"bid_id": bid_id})

    def count(self) -> int:
        return self.collection.count()

    def drop(self) -> None:
        _client().delete_collection(self.collection.name)
