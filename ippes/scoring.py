"""Weighted compliance scores and the proposal ranking."""
from collections.abc import Mapping, Sequence

from ippes.case import GRADE_CREDIT


def weighted_score(grades: Mapping[str, str], weights: Mapping[str, float]) -> float:
    """Full credit earns the weight, partial earns half, an unaddressed requirement earns nothing."""
    return sum(weights[requirement_id] * GRADE_CREDIT[grade] for requirement_id, grade in grades.items())


def competition_ranks(scores: Sequence[float]) -> list[int]:
    """Rank scores from highest; equal scores share the better rank (1, 2, 2, 4)."""
    return [1 + sum(other > score for other in scores) for score in scores]
