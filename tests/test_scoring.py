from ippes.scoring import competition_ranks, weighted_score


def test_weighted_score_gives_full_half_or_no_credit():
    weights = {"A": 12, "B": 5, "C": 8}
    grades = {"A": "full", "B": "partial", "C": "absent"}

    assert weighted_score(grades, weights) == 14.5


def test_equal_scores_share_a_rank():
    assert competition_ranks([96, 70, 70, 28.5]) == [1, 2, 2, 4]
