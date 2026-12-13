import pytest

from ippes.case import load_case
from ippes.vectorstore import VectorStore
from tests.fakes import fake_embedder

CASE = load_case()


@pytest.fixture
def store():
    store = VectorStore(fake_embedder(), collection="test-store")
    for bid in CASE.bids:
        store.add(bid)
    yield store
    store.drop()


def test_search_is_confined_to_one_bid(store):
    similarities = store.similarities("palmyra", "bid guarantee from a licensed commercial bank")

    assert set(similarities) == {p.id for p in CASE.bid("palmyra").passages}


def test_most_similar_passage_shares_the_query_words(store):
    similarities = store.similarities("saffron", "bid guarantee licensed commercial bank")

    assert max(similarities, key=similarities.get) == "p5b"


def test_adding_a_bid_twice_keeps_one_copy(store):
    store.add(CASE.bid("ember"))

    assert store.count() == 54
