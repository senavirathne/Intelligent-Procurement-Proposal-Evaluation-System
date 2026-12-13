"""Passage embeddings in Chroma, one collection per bid, so a search cannot cross bids."""
from __future__ import annotations

import chromadb
from chromadb.config import Settings

from ippes.case import Bid
from ippes.models import Embedder

HNSW = {"hnsw": {"space": "cosine", "ef_construction": 200, "ef_search": 200}}
_CLIENT = None


def _client():
    global _CLIENT
    if _CLIENT is None:
        _CLIENT = chromadb.EphemeralClient(Settings(anonymized_telemetry=False))
    return _CLIENT


class VectorStore:
    def __init__(self, embedder: Embedder, namespace: str = "passages"):
        self.embedder, self.namespace = embedder, namespace
        self.bid_ids: set[str] = set()

    def add(self, bid: Bid) -> None:
        vectors = self.embedder.embed([p.text for p in bid.passages], "passage")
        self._collection(bid.id).upsert(
            ids=[p.id for p in bid.passages],
            embeddings=vectors.tolist(),
            metadatas=[{"bid_id": bid.id, "page": p.page} for p in bid.passages],
            documents=[p.text for p in bid.passages],
        )
        self.bid_ids.add(bid.id)

    def search(self, bid_id: str, query: str, k: int = 10) -> dict[str, float]:
        """Cosine similarity of the k passages of one bid nearest to the query."""
        if bid_id not in self.bid_ids:
            return {}
        collection = self._collection(bid_id)
        vector = self.embedder.embed([query], "query")[0]
        result = collection.query(query_embeddings=[vector.tolist()], n_results=min(k, collection.count()),
                                  include=["distances"])
        return {passage_id: 1 - d for passage_id, d in zip(result["ids"][0], result["distances"][0])}

    def remove(self, bid_id: str) -> None:
        if bid_id in self.bid_ids:
            _client().delete_collection(self._name(bid_id))
            self.bid_ids.discard(bid_id)

    def count(self) -> int:
        return sum(self._collection(b).count() for b in self.bid_ids)

    def drop(self) -> None:
        for bid_id in list(self.bid_ids):
            self.remove(bid_id)

    def _collection(self, bid_id: str):
        return _client().get_or_create_collection(self._name(bid_id), configuration=HNSW, embedding_function=None)

    def _name(self, bid_id: str) -> str:
        return f"{self.namespace}-{bid_id}"
