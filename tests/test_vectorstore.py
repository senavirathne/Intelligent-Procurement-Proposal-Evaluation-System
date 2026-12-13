import pytest

from ippes.case import load_case
from ippes.vectorstore import VectorStore
from tests.fakes import fake_embedder

CASE = load_case()


@pytest.fixture
def store():
    store = VectorStore(fake_embedder(), namespace="test-store")
    for bid in CASE.bids:
        store.add(bid)
    yield store
    store.drop()


def test_search_is_confined_to_one_bid_and_returns_k_passages(store):
    similarities = store.search("palmyra", "bid guarantee from a licensed commercial bank", k=5)

    assert len(similarities) == 5
    assert set(similarities) <= {p.id for p in CASE.bid("palmyra").passages}


def test_most_similar_passage_shares_the_query_words(store):
    similarities = store.search("saffron", "bid guarantee licensed commercial bank")

    assert max(similarities, key=similarities.get) == "p5b"


def test_unknown_bid_returns_nothing(store):
    assert store.search("unknown", "bid guarantee") == {}


def test_adding_a_bid_twice_keeps_one_copy(store):
    store.add(CASE.bid("ember"))

    assert store.count() == 54


def test_removing_a_bid_deletes_its_collection(store):
    store.remove("ember")

    assert store.count() == 36
    assert store.search("ember", "menu") == {}
