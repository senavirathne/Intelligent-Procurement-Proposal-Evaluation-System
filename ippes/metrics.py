"""Ranked-retrieval, classification and ranking-agreement metrics."""
import math
import random
from collections.abc import Sequence

from ippes.case import GRADES


def precision_at_k(ranking: Sequence[str], relevant: set[str], k: int) -> float:
    return _hits(ranking, relevant, k) / k


def recall_at_k(ranking: Sequence[str], relevant: set[str], k: int) -> float:
    return _hits(ranking, relevant, k) / len(relevant)


def average_precision(ranking: Sequence[str], relevant: set[str]) -> float:
    found, total = 0, 0.0
    for position, item in enumerate(ranking, start=1):
        if item in relevant:
            found += 1
            total += found / position
    return total / len(relevant)


def ndcg_at_k(ranking: Sequence[str], relevant: set[str], k: int) -> float:
    dcg = sum(1 / math.log2(i + 2) for i, item in enumerate(ranking[:k]) if item in relevant)
    ideal = sum(1 / math.log2(i + 2) for i in range(min(k, len(relevant))))
    return dcg / ideal


def reciprocal_rank(ranking: Sequence[str], relevant: set[str]) -> float:
    return next((1 / position for position, item in enumerate(ranking, start=1) if item in relevant), 0.0)


def ranking_metrics(ranking: Sequence[str], relevant: set[str]) -> dict[str, float]:
    """The per-query measures reported in the benchmark."""
    return {
        "P@1": precision_at_k(ranking, relevant, 1),
        "P@3": precision_at_k(ranking, relevant, 3),
        "R@3": recall_at_k(ranking, relevant, 3),
        "R@5": recall_at_k(ranking, relevant, 5),
        "MRR": reciprocal_rank(ranking, relevant),
        "MAP": average_precision(ranking, relevant),
        "nDCG@3": ndcg_at_k(ranking, relevant, 3),
        "nDCG@5": ndcg_at_k(ranking, relevant, 5),
    }


def classification_report(reference: Sequence[str], predicted: Sequence[str], labels=GRADES) -> dict:
    confusion = {r: {p: 0 for p in labels} for r in labels}
    for r, p in zip(reference, predicted, strict=True):
        confusion[r][p] += 1
    f1 = {}
    for label in labels:
        true_positive = confusion[label][label]
        reference_count = sum(confusion[label].values())
        predicted_count = sum(confusion[r][label] for r in labels)
        denominator = reference_count + predicted_count
        f1[label] = 2 * true_positive / denominator if denominator else 0.0
    correct = sum(confusion[label][label] for label in labels)
    return {
        "accuracy": correct / len(reference),
        "macro_f1": sum(f1.values()) / len(labels),
        "f1": f1,
        "confusion": confusion,
    }


def cohen_kappa(a: Sequence[str], b: Sequence[str]) -> float:
    """Agreement between two labelings beyond what their label frequencies give by chance."""
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / n
    labels = set(a) | set(b)
    expected = sum((list(a).count(label) / n) * (list(b).count(label) / n) for label in labels)
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def kendall_tau(a: Sequence[float], b: Sequence[float]) -> float:
    """Kendall's tau-b between two score lists for the same items."""
    concordant = discordant = ties_a = ties_b = 0
    for i in range(len(a)):
        for j in range(i + 1, len(a)):
            da, db = _sign(a[i] - a[j]), _sign(b[i] - b[j])
            if da == 0 and db == 0:
                continue
            if da == 0:
                ties_a += 1
            elif db == 0:
                ties_b += 1
            elif da == db:
                concordant += 1
            else:
                discordant += 1
    denominator = math.sqrt((concordant + discordant + ties_a) * (concordant + discordant + ties_b))
    return (concordant - discordant) / denominator if denominator else 0.0


def paired_randomization_test(a: Sequence[float], b: Sequence[float], iterations: int = 10000, seed: int = 0) -> float:
    """Two-sided p-value for the mean per-query difference, flipping the sign of each pair at random."""
    differences = [x - y for x, y in zip(a, b, strict=True)]
    observed = abs(sum(differences))
    if observed == 0:
        return 1.0
    rng = random.Random(seed)
    extreme = sum(
        abs(sum(d if rng.random() < 0.5 else -d for d in differences)) >= observed - 1e-12
        for _ in range(iterations))
    return (extreme + 1) / (iterations + 1)


def mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _hits(ranking: Sequence[str], relevant: set[str], k: int) -> int:
    return sum(1 for item in ranking[:k] if item in relevant)


def _sign(x: float) -> int:
    return (x > 0) - (x < 0)
