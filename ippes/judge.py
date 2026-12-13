"""RAG judge: DeepSeek grades each requirement check from the retrieved passages of one bid.

A citation counts only when its passage was retrieved for this bid and its quote occurs in
that passage. Anything else is treated as unsupported, so a fluent but unfounded answer
cannot earn credit.
"""
from __future__ import annotations

from ippes.assessment import Evidence, Finding, RuleAssessor, grade_from
from ippes.case import Bid, Requirement, Rubric
from ippes.llm import ChatModel, parse_json
from ippes.models import ModelUnavailable
from ippes.retrieval import BidIndex, Hit, Retriever
from ippes.text import normalize

SYSTEM = (
    "You assist a public procurement evaluation committee. You assess one vendor proposal against one "
    "requirement of a Request for Proposal, using only the passages supplied. Do not rely on outside "
    "knowledge or assume facts the passages do not state. Reply with a single JSON object."
)

INSTRUCTIONS = """For each condition decide:
- "met": a passage commits to the condition for this bidder without limiting it.
- "contradicted": a passage refuses it, offers less, or limits it (for example a shorter validity, longer notice, a surcharge, a document that is pending or only available on request).
- "not_met": no passage addresses it.
For "met" and "contradicted", copy the shortest exact span from the passage that decides it.
Under "limitations", list any other passage that qualifies the offer for this requirement.

Return JSON in this form:
{"checks": [{"label": "<condition exactly as listed>", "status": "met|contradicted|not_met", "passage_id": "<id or null>", "quote": "<exact span or empty>"}],
 "limitations": [{"passage_id": "<id>", "quote": "<exact span>", "reason": "<under 12 words>"}],
 "summary": "<one sentence for the committee>"}"""


def judge_messages(requirement: Requirement, hits: list[Hit]) -> list[dict]:
    conditions = "\n".join(f"- {c.label}" for c in requirement.checks)
    passages = "\n\n".join(f"[{h.passage.id}] (page {h.passage.page}) {h.passage.text}" for h in hits)
    prompt = (f"Requirement {requirement.id}: {requirement.title}\n"
              f"Tender clause: {requirement.clause}\n"
              f"What the committee needs: {requirement.description}\n\n"
              f"Conditions:\n{conditions}\n\nPassages from the proposal:\n{passages}\n\n{INSTRUCTIONS}")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]


def grounded(hits_by_id: dict[str, Hit], passage_id, quote) -> bool:
    """The passage was retrieved for this bid and contains the quote."""
    hit = hits_by_id.get(passage_id or "")
    span = normalize(quote or "")
    return bool(hit and len(span) >= 4 and span in normalize(hit.passage.text))


class LlmAssessor:
    name = "llm"

    def __init__(self, retriever: Retriever, chat: ChatModel, fallback: RuleAssessor, depth: int = 6):
        self.retriever, self.chat, self.fallback, self.depth = retriever, chat, fallback, depth

    def assess_bid(self, bid: Bid, rubric: Rubric) -> list[Finding]:
        index = self.retriever.index(bid)
        return [self.assess(index, r) for r in rubric.requirements]

    def assess(self, index: BidIndex, requirement: Requirement) -> Finding:
        hits = self.retriever.rank(index, requirement)[:self.depth]
        try:
            reply = parse_json(self.chat.complete(judge_messages(requirement, hits), json_output=True)["content"])
        except ModelUnavailable:
            reply = None
        if reply is None:
            finding = self.fallback.assess(index, requirement)
            return Finding(**{**finding.__dict__, "assessor": "rules (fallback)"})
        return self._finding(index.bid.id, requirement, hits, reply)

    def _finding(self, bid_id: str, requirement: Requirement, hits: list[Hit], reply: dict) -> Finding:
        hits_by_id = {h.passage.id: h for h in hits}
        answers = {str(c.get("label", "")).strip().lower(): c for c in reply.get("checks", []) if isinstance(c, dict)}
        matched, alerts, quotes, ungrounded = {}, {}, {}, 0
        for condition in requirement.checks:
            answer = answers.get(condition.label.lower(), {})
            status = answer.get("status")
            if status not in ("met", "contradicted"):
                continue
            if not grounded(hits_by_id, answer.get("passage_id"), answer.get("quote")):
                ungrounded += 1
                continue
            bucket = matched if status == "met" else alerts
            note = condition.label if status == "met" else f"Contradicts: {condition.label}"
            bucket.setdefault(answer["passage_id"], []).append(note)
            quotes.setdefault(answer["passage_id"], []).append(str(answer["quote"]))
        for limitation in reply.get("limitations", []):
            if not isinstance(limitation, dict):
                continue
            if grounded(hits_by_id, limitation.get("passage_id"), limitation.get("quote")):
                reason = str(limitation.get("reason") or "Limits the offer")
                alerts.setdefault(limitation["passage_id"], []).append(reason)
                quotes.setdefault(limitation["passage_id"], []).append(str(limitation["quote"]))
            else:
                ungrounded += 1
        covered = {label for labels in matched.values() for label in labels}
        evidence = tuple(
            Evidence(h.passage, h.score, tuple(matched.get(h.passage.id, [])), tuple(alerts.get(h.passage.id, [])),
                     tuple(dict.fromkeys(quotes.get(h.passage.id, []))))
            for h in hits if h.passage.id in matched or h.passage.id in alerts)
        missing = tuple(c.label for c in requirement.checks if c.label not in covered)
        return Finding(
            bid_id=bid_id, requirement=requirement,
            grade=grade_from(covered, missing, qualified=bool(alerts)),
            covered=tuple(c.label for c in requirement.checks if c.label in covered), missing=missing,
            evidence=evidence, candidates=tuple(hits[:3]), assessor=self.name,
            summary=str(reply.get("summary") or ""), ungrounded=ungrounded,
        )
