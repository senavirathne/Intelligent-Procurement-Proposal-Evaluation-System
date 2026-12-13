"""Gaps, risks and clarification questions for requirements a bid does not fully meet.

The writer sees one bid's passages only. Questions that cite passages from elsewhere or name
another bidder are removed, so one vendor's offer cannot leak into another vendor's request.
"""
from __future__ import annotations

from dataclasses import dataclass

from ippes.assessment import Finding
from ippes.case import Bid
from ippes.llm import ChatModel, parse_json
from ippes.models import ModelUnavailable
from ippes.rules import QUALIFICATION

RISK_LEVELS = ("high", "medium", "low")

SYSTEM = (
    "You draft clarification requests that a public procurement evaluation committee sends to one bidder. "
    "Use only the requirement and the bidder's passages supplied. Questions must be neutral, answerable "
    "with a document or a specific fact, and must not mention any other bidder. Reply with a JSON object."
)


@dataclass(frozen=True)
class Question:
    text: str
    cites: tuple[str, ...]


@dataclass(frozen=True)
class Clarification:
    bid_id: str
    requirement_id: str
    gap: str
    risk_level: str
    risk_reason: str
    questions: tuple[Question, ...]
    points_at_stake: float
    source: str


def clarification_messages(finding: Finding, bid: Bid) -> list[dict]:
    r = finding.requirement
    passages = {e.passage.id: e.passage for e in finding.evidence}
    passages.update({h.passage.id: h.passage for h in finding.candidates})
    listed = "\n".join(f"[{p.id}] (page {p.page}) {p.text}" for p in passages.values()) or "(no relevant passage found)"
    alerts = "\n".join(f"- [{p.id}] {reason}" for p, reason in finding.alerts) or "- none"
    prompt = f"""Bidder: {bid.name}
Requirement {r.id}: {r.title} ({r.weight} of 100 points; tender {r.clause}, page {r.page})
What the committee needs: {r.description}
Assessment: {finding.grade}. Conditions supported: {", ".join(finding.covered) or "none"}. Conditions missing: {", ".join(finding.missing) or "none"}.
Qualifications found:
{alerts}

Passages from this bidder:
{listed}

Return JSON:
{{"gap": "<one sentence naming what is missing or qualified>",
 "risk": {{"level": "high|medium|low", "reason": "<one sentence on the consequence for the evaluation>"}},
 "questions": [{{"text": "<one question to the bidder>", "cites": ["<passage ids the question refers to, or none if the bid is silent>"]}}]}}
Ask one or two questions."""
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]


class ClarificationWriter:
    def __init__(self, chat: ChatModel | None):
        self.chat = chat

    def draft(self, finding: Finding, bid: Bid, other_bidders: list[str]) -> Clarification | None:
        if finding.grade == "full":
            return None
        reply = None
        if self.chat is not None:
            try:
                reply = parse_json(self.chat.complete(clarification_messages(finding, bid), json_output=True)["content"])
            except ModelUnavailable:
                reply = None
        return self._from_reply(finding, bid, other_bidders, reply) or self.template(finding)

    def _from_reply(self, finding: Finding, bid: Bid, other_bidders: list[str], reply: dict | None):
        if not reply or not str(reply.get("gap", "")).strip():
            return None
        known = {p.id for p in bid.passages}
        questions = []
        for item in reply.get("questions", [])[:2]:
            text = str(item.get("text", "")).strip() if isinstance(item, dict) else ""
            if not text or any(name.lower() in text.lower() for name in other_bidders):
                continue
            questions.append(Question(text, tuple(c for c in item.get("cites", []) if c in known)))
        if not questions:
            return None
        risk = reply.get("risk") if isinstance(reply.get("risk"), dict) else {}
        level = str(risk.get("level", "")).lower()
        return Clarification(
            bid_id=bid.id, requirement_id=finding.requirement.id, gap=str(reply["gap"]).strip(),
            risk_level=level if level in RISK_LEVELS else template_risk(finding),
            risk_reason=str(risk.get("reason") or finding.requirement.risk),
            questions=tuple(questions), points_at_stake=finding.requirement.weight - finding.points, source="llm",
        )

    @staticmethod
    def template(finding: Finding) -> Clarification:
        r = finding.requirement
        cited = tuple(e.passage.id for e in finding.evidence)
        refs = ", ".join(f"p.{e.passage.page} §{e.passage.id}" for e in finding.evidence)
        location = f"Please refer to {refs}." if refs else "No supporting passage was identified in your proposal."
        return Clarification(
            bid_id=finding.bid_id, requirement_id=r.id, gap=template_gap(finding),
            risk_level=template_risk(finding), risk_reason=r.risk,
            questions=(Question(f"Could you {r.request}? {location} Tender p.{r.page}, {r.clause}.", cited),),
            points_at_stake=r.weight - finding.points, source="template",
        )


def template_gap(finding: Finding) -> str:
    title = finding.requirement.title
    if finding.grade == "absent":
        return f"No passage addresses {title.lower()} ({', '.join(finding.missing)})."
    parts = []
    if finding.missing:
        parts.append(f"{', '.join(finding.missing)} not established")
    if finding.alerts:
        where = ", ".join(dict.fromkeys(f"p.{p.page} ({p.id})" for p, _ in finding.alerts))
        reasons = [r for _, r in finding.alerts if r != QUALIFICATION]
        detail = f": {'; '.join(dict.fromkeys(r.lower() for r in reasons))}" if reasons else ""
        parts.append(f"the offer is qualified on {where}{detail}")
    return f"{title}: " + ", and ".join(parts) + "."


def template_risk(finding: Finding) -> str:
    """High for unaddressed eligibility or commercial requirements and for large shortfalls."""
    at_stake = finding.requirement.weight - finding.points
    if finding.grade == "absent" and finding.requirement.category in ("Eligibility", "Commercial"):
        return "high"
    if at_stake >= 8:
        return "high"
    return "medium" if at_stake >= 4 else "low"
