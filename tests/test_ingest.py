import json

import pytest

from ippes.case import ROOT, load_case
from ippes.ingest import MAX_BYTES, ImportError_, read_bid

CASE = load_case()
DOCUMENTS = ROOT / "coursework" / "documents"


def test_project_pdf_round_trips_to_the_same_passages():
    bid = read_bid("saffron.pdf", (DOCUMENTS / "saffron.pdf").read_bytes())

    original = CASE.bid("saffron")
    assert [p.id for p in bid.passages] == [p.id for p in original.passages]
    assert [p.page for p in bid.passages] == [p.page for p in original.passages]
    assert bid.passage("p5b").text == original.passage("p5b").text


def test_text_file_splits_pages_and_paragraphs():
    text = "Our kitchen is in Kotte.\n\nWe accept orders on one day's notice.\f" \
           "Prices are in LKR and include taxes."

    bid = read_bid("Lotus Catering.txt", text.encode())

    assert bid.name == "Lotus Catering"
    assert [(p.page, p.id) for p in bid.passages] == [(1, "p1-1"), (1, "p1-2"), (2, "p2-1")]
    assert bid.id.startswith("upload-")


def test_long_paragraphs_become_sentence_windows():
    sentence = "The caterer serves a hot buffet in chafing dishes every day. "
    bid = read_bid("long.txt", (sentence * 40).encode())

    assert len(bid.passages) > 1
    assert all(len(p.text.split()) <= 130 for p in bid.passages)


def test_json_bid_uses_the_case_layout():
    raw = {"name": "Json Bid", "pages": [{"title": "Offer", "passages": [{"id": "a1", "text": "Bid guarantee attached."}]}]}

    bid = read_bid("bid.json", json.dumps(raw).encode())

    assert bid.name == "Json Bid" and bid.passage("a1").page_title == "Offer"


@pytest.mark.parametrize("name,content,message", [
    ("bid.docx", b"x", "PDF, TXT or JSON"),
    ("empty.txt", b"   ", "No readable text"),
    ("big.txt", b"x" * (MAX_BYTES + 1), "8 MB"),
    ("bad.json", b"{not json", "JSON"),
])
def test_unusable_files_are_rejected_with_a_reason(name, content, message):
    with pytest.raises(ImportError_, match=message):
        read_bid(name, content)
