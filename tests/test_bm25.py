import math

import pytest

from ippes.bm25 import BM25


def test_rare_terms_outweigh_common_terms():
    index = BM25(["kitchen licence", "kitchen menu", "kitchen staff"])

    scores = index.scores("kitchen licence")

    assert scores[0] > scores[1] == scores[2]


def test_score_matches_the_okapi_formula():
    index = BM25(["guarantee bank", "menu"])
    n, df = 2, 1
    idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
    mean_length = (2 + 1) / 2
    tf_part = (1 * 2.2) / (1 + 1.2 * (0.25 + 0.75 * 2 / mean_length))

    assert index.scores("guarantee")[0] == pytest.approx(idf * tf_part)


def test_repeated_query_terms_count_once():
    index = BM25(["invoice weekly", "menu"])

    assert index.scores("invoice invoice") == index.scores("invoice")


def test_unknown_terms_score_zero():
    assert BM25(["menu"]).scores("guarantee") == [0.0]
