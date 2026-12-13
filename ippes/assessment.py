"""Grade each requirement for a bid and total the weighted score."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Protocol

from ippes.case import GRADE_CREDIT, GRADES, Bid, Passage, Requirement, Rubric
from ippes.retrieval import BidIndex, Hit, Retriever
from ippes.rules import qualifications, recognized
from ippes.scoring import competition_ranks


@dataclass(frozen=True)
class Evidence:
    passage: Passage
    retrieval_score: float
    matched: tuple[str, ...]
    alerts: tuple[str, ...]
    quotes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Finding:
    bid_id: str
    requirement: Requirement
    grade: str
    covered: tuple[str, ...]
    missing: tuple[str, ...]
    evidence: tuple[Evidence, ...]
    candidates: tuple[Hit, ...]
    assessor: str
    summary: str = ""
    ungrounded: int = 0

    @property
    def points(self) -> float:
        return self.requirement.weight * GRADE_CREDIT[self.grade]

    @property
    def alerts(self) -> list[tuple[Passage, str]]:
        return [(e.passage, reason) for e in self.evidence for reason in e.alerts]


@dataclass(frozen=True)
class BidResult:
    bid: Bid
    findings: tuple[Finding, ...]
    rank: int = 0

    @property
    def score(self) -> float:
        return sum(f.points for f in self.findings)

    @property
    def counts(self) -> dict[str, int]:
        tally = Counter(f.grade for f in self.findings)
        return {grade: tally[grade] for grade in GRADES}

    def finding(self, requirement_id: str) -> Finding:
        return next(f for f in self.findings if f.requirement.id == requirement_id)


class Assessor(Protocol):
    name: str

    def assess_bid(self, bid: Bid, rubric: Rubric) -> list[Finding]: ...


def grade_from(covered, missing, qualified: bool) -> str:
    """No supported check is unaddressed; a missing or qualified check caps the grade at partial."""
    if not covered:
        return "absent"
    return "full" if not missing and not qualified else "partial"


class RuleAssessor:
    """Applies the rubric's patterns to the passages that mention the requirement's concept."""

    name = "rules"

    def __init__(self, retriever: Retriever, depth: int = 5):
        self.retriever, self.depth = retriever, depth

    def assess_bid(self, bid: Bid, rubric: Rubric) -> list[Finding]:
        index = self.retriever.index(bid)
        return [self.assess(index, r) for r in rubric.requirements]

    def assess(self, index: BidIndex, requirement: Requirement) -> Finding:
        hits = self.retriever.rank(index, requirement)
        anchored = index.anchored(requirement.id)
        position_of = {p.id: i for i, p in enumerate(index.bid.passages)}
        evidence = []
        for position, hit in enumerate(hits):
            if not anchored[position_of[hit.passage.id]]:
                continue
            text = index.normalized[position_of[hit.passage.id]]
            alerts = qualifications(requirement, text)
            if position >= self.depth and not alerts:
                continue
            matched = [c.label for c in requirement.checks if recognized(c, text)]
            if matched or alerts:
                evidence.append(Evidence(hit.passage, hit.score, tuple(matched), tuple(alerts)))
        covered = {label for e in evidence for label in e.matched}
        missing = tuple(c.label for c in requirement.checks if c.label not in covered)
        return Finding(
            bid_id=index.bid.id, requirement=requirement,
            grade=grade_from(covered, missing, any(e.alerts for e in evidence)),
            covered=tuple(c.label for c in requirement.checks if c.label in covered), missing=missing,
            evidence=tuple(evidence), candidates=tuple(h for h in hits[:3] if h.score > 0), assessor=self.name,
        )


def evaluate(bids, rubric: Rubric, assessor: Assessor) -> list[BidResult]:
    """Assess every bid, then order by score. Equal scores share a rank."""
    return ranked([BidResult(bid=b, findings=tuple(assessor.assess_bid(b, rubric))) for b in bids])


def ranked(results: list[BidResult]) -> list[BidResult]:
    """Order results by score; equal scores share a rank."""
    ordered = sorted(results, key=lambda r: (-r.score, r.bid.name))
    ranks = competition_ranks([r.score for r in ordered])
    return [BidResult(bid=r.bid, findings=r.findings, rank=k) for r, k in zip(ordered, ranks)]
