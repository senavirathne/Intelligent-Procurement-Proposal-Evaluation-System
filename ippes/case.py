"""The procurement case: rubric, vendor bids and reference judgments."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

GRADES = ("full", "partial", "absent")
GRADE_LABELS = {"full": "Fully met", "partial": "Partially met", "absent": "Not addressed"}
GRADE_CREDIT = {"full": 1.0, "partial": 0.5, "absent": 0.0}


@dataclass(frozen=True)
class Check:
    """One condition a requirement needs, recognised by a pattern or a validity date."""
    label: str
    pattern: str | None = None
    exclude: str | None = None
    scope: str = "sentence"
    date_target: str | None = None
    date_role: str | None = None


@dataclass(frozen=True)
class Requirement:
    id: str
    title: str
    category: str
    weight: float
    description: str
    clause: str
    page: int
    aliases: tuple[str, ...]
    checks: tuple[Check, ...]
    adverse: tuple[str, ...]
    risk: str
    request: str

    @property
    def query(self) -> str:
        return f"{self.title} {self.description}"


@dataclass(frozen=True)
class Rubric:
    version: str
    title: str
    reference: str
    source: str
    closing: str
    period: str
    requirements: tuple[Requirement, ...]

    def requirement(self, requirement_id: str) -> Requirement:
        return next(r for r in self.requirements if r.id == requirement_id)


@dataclass(frozen=True)
class Passage:
    bid_id: str
    id: str
    page: int
    page_title: str
    text: str


@dataclass(frozen=True)
class Bid:
    id: str
    name: str
    summary: str
    passages: tuple[Passage, ...]

    def passage(self, passage_id: str) -> Passage:
        return next(p for p in self.passages if p.id == passage_id)

    @property
    def page_count(self) -> int:
        return max((p.page for p in self.passages), default=0)


@dataclass(frozen=True)
class Judgment:
    bid_id: str
    requirement_id: str
    grade: str
    relevant: tuple[str, ...]
    rationale: str


@dataclass(frozen=True)
class Case:
    rubric: Rubric
    bids: tuple[Bid, ...]
    judgments: tuple[Judgment, ...]

    def bid(self, bid_id: str) -> Bid:
        return next(b for b in self.bids if b.id == bid_id)

    def judgment(self, bid_id: str, requirement_id: str) -> Judgment:
        return next(j for j in self.judgments if j.bid_id == bid_id and j.requirement_id == requirement_id)


def load_case(data: Path = DATA, judgments: Path | None = None) -> Case:
    judgments = judgments or data.parent / "evaluation" / "judgments.json"
    return Case(
        rubric=rubric_from_dict(_read(data / "rubric.json")),
        bids=tuple(bid_from_dict(raw) for raw in _read(data / "bids.json")),
        judgments=tuple(_judgment(raw) for raw in _read(judgments)),
    )


def rubric_from_dict(raw: dict) -> Rubric:
    return Rubric(
        version=raw["version"], title=raw["title"], reference=raw["reference"], source=raw["source"],
        closing=raw["closing"], period=raw["period"],
        requirements=tuple(_requirement(r) for r in raw["requirements"]),
    )


def bid_from_dict(raw: dict) -> Bid:
    """Build a bid from the pages-of-passages layout used by data/bids.json and imports."""
    passages = tuple(
        Passage(bid_id=raw["id"], id=p["id"], page=number, page_title=page.get("title", f"Page {number}"), text=p["text"])
        for number, page in enumerate(raw["pages"], start=1)
        for p in page["passages"]
    )
    return Bid(id=raw["id"], name=raw["name"], summary=raw.get("summary", ""), passages=passages)


def _requirement(raw: dict) -> Requirement:
    return Requirement(
        id=raw["id"], title=raw["title"], category=raw["category"], weight=raw["weight"],
        description=raw["description"], clause=raw["clause"], page=raw["page"],
        aliases=tuple(raw["aliases"]),
        checks=tuple(_check(c) for c in raw["checks"]),
        adverse=tuple(raw["adverse"]), risk=raw["risk"], request=raw["request"],
    )


def _check(raw: dict) -> Check:
    return Check(
        label=raw["label"], pattern=raw.get("pattern"), exclude=raw.get("exclude"),
        scope=raw.get("scope", "sentence"), date_target=raw.get("dateTarget"), date_role=raw.get("dateRole"),
    )


def _judgment(raw: dict) -> Judgment:
    return Judgment(
        bid_id=raw["bid"], requirement_id=raw["req"], grade=raw["grade"],
        relevant=tuple(raw["relevant"]), rationale=raw["rationale"],
    )


def _read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))
