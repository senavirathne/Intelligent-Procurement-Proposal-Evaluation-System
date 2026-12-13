import numpy as np
import pytest

from ippes.models import Embedder, JsonCache, ModelUnavailable, Reranker
from tests.fakes import FakeCrossEncoder, FakeSentenceModel


def test_embeddings_are_replayed_from_the_cache_without_the_model(tmp_path):
    calls = []
    cache = JsonCache(tmp_path / "embeddings.json")
    first = Embedder("fake", cache, loader=lambda name: FakeSentenceModel(calls)).embed(["menu", "bank"], "passage")
    cache.save()

    replayed = Embedder("fake", JsonCache(tmp_path / "embeddings.json"), loader=None).embed(["menu", "bank"], "passage")

    assert np.allclose(first, replayed, atol=1e-6)
    assert len(calls) == 1


def test_only_uncached_texts_reach_the_model(tmp_path):
    calls = []
    embedder = Embedder("fake", JsonCache(tmp_path / "e.json"), loader=lambda name: FakeSentenceModel(calls))

    embedder.embed(["menu"], "passage")
    embedder.embed(["menu", "bank"], "passage")

    assert calls == [["menu"], ["bank"]]


def test_queries_get_the_retrieval_instruction_and_their_own_cache_entries(tmp_path):
    calls = []
    embedder = Embedder("fake", JsonCache(tmp_path / "e.json"), loader=lambda name: FakeSentenceModel(calls))

    embedder.embed(["bid security"], "query")
    embedder.embed(["bid security"], "passage")

    assert calls == [[Embedder.QUERY_INSTRUCTION + "bid security"], ["bid security"]]


def test_a_cache_miss_without_a_model_is_reported(tmp_path):
    with pytest.raises(ModelUnavailable):
        Embedder("fake", JsonCache(tmp_path / "e.json"), loader=None).embed(["menu"], "query")


def test_reranker_scores_are_cached_per_pair(tmp_path):
    calls = []
    cache = JsonCache(tmp_path / "rerank.json")
    reranker = Reranker("fake", cache, loader=lambda name: FakeCrossEncoder(calls))

    scores = reranker.scores("bank guarantee", ["the bank guarantee", "menu"])
    again = reranker.scores("bank guarantee", ["the bank guarantee"])

    assert scores == [2.0, 0.0]
    assert again == [2.0]
    assert len(calls) == 1


def test_cache_file_is_written_only_after_new_entries(tmp_path):
    path = tmp_path / "e.json"
    cache = JsonCache(path)
    cache.save()
    assert not path.exists()

    cache.put("k", [1.0])
    cache.save()
    assert JsonCache(path).get("k") == [1.0]
