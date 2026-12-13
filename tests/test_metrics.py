import math

import pytest

from ippes.metrics import (
    average_precision, classification_report, cohen_kappa, kendall_tau, ndcg_at_k, paired_randomization_test,
    precision_at_k, recall_at_k, reciprocal_rank)

RANKING = ["a", "b", "c", "d"]


def test_precision_and_recall_at_k():
    assert precision_at_k(RANKING, {"b", "d"}, 3) == pytest.approx(1 / 3)
    assert recall_at_k(RANKING, {"b", "d"}, 3) == pytest.approx(1 / 2)


def test_average_precision_uses_every_relevant_position():
    # Relevant at ranks 2 and 4: (1/2 + 2/4) / 2
    assert average_precision(RANKING, {"b", "d"}) == pytest.approx(0.5)


def test_average_precision_counts_unretrieved_relevant_items_as_misses():
    assert average_precision(RANKING, {"a", "z"}) == pytest.approx(0.5)


def test_ndcg_discounts_late_hits_against_the_ideal_order():
    expected = (1 / math.log2(3)) / (1 + 1 / math.log2(3))
    assert ndcg_at_k(RANKING, {"b", "c"}, 3) == pytest.approx(
        (1 / math.log2(3) + 1 / math.log2(4)) / (1 + 1 / math.log2(3)))
    assert ndcg_at_k(RANKING, {"b", "z"}, 3) == pytest.approx(expected)


def test_reciprocal_rank():
    assert reciprocal_rank(RANKING, {"c"}) == pytest.approx(1 / 3)
    assert reciprocal_rank(RANKING, {"z"}) == 0


def test_classification_report_counts_confusion_and_macro_f1():
    report = classification_report(
        reference=["full", "full", "partial", "absent"],
        predicted=["full", "partial", "partial", "absent"])

    assert report["accuracy"] == pytest.approx(0.75)
    assert report["confusion"]["full"] == {"full": 1, "partial": 1, "absent": 0}
    # F1: full 2/3, partial 2/3, absent 1
    assert report["macro_f1"] == pytest.approx((2 / 3 + 2 / 3 + 1) / 3)


def test_kendall_tau_is_one_for_identical_order_and_minus_one_for_reversed():
    assert kendall_tau([3, 2, 1], [30, 20, 10]) == pytest.approx(1)
    assert kendall_tau([3, 2, 1], [10, 20, 30]) == pytest.approx(-1)


def test_paired_randomization_test_detects_a_consistent_difference():
    better = [0.9] * 12
    worse = [0.1] * 12

    assert paired_randomization_test(better, worse) < 0.01
    assert paired_randomization_test(better, better) == 1.0


def test_cohen_kappa_is_one_for_identical_labels_and_zero_at_chance():
    assert cohen_kappa(["full", "partial", "absent"], ["full", "partial", "absent"]) == pytest.approx(1)
    assert cohen_kappa(["full", "full", "partial", "partial"], ["full", "partial", "full", "partial"]) == pytest.approx(0)
