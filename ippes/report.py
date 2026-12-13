"""Committee briefing: an LLM summary of the evaluation, with every citation checked."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ippes.agent import AgentFinding
from ippes.assessment import BidResult
from ippes.case import Case
from ippes.clarify import Clarification
from ippes.llm import ChatModel
from ippes.models import ModelUnavailable

CITATION = re.compile(r"\[([a-z0-9-]+):([\w.-]+)\]")
CAVEAT = ("The ranking reflects documented compliance under the coursework weights. The decision remains with the "
          "evaluation committee, which must verify original documents, inspect premises and compare costs.")

SYSTEM = (
    "You write briefings for a public procurement evaluation committee. Use only the facts supplied. "
    "Cite proposal passages as [bid_id:passage_id] exactly as given. Do not recommend an award; "
    "summarise evidence, risks and the clarifications to request."
)


@dataclass(frozen=True)
class CommitteeReport:
    markdown: str
    source: str
    removed_citations: int = 0


def committee_report(case: Case, results: list[BidResult], clarifications: list[Clarification],
                     findings: list[AgentFinding], chat: ChatModel | None) -> CommitteeReport:
    if chat is not None:
        try:
            reply = chat.complete(_messages(results, clarifications, findings), max_tokens=2500)
        except ModelUnavailable:
            reply = None
        if reply and (reply.get("content") or "").strip():
            markdown, removed = verify_citations(reply["content"].strip(), case)
            return CommitteeReport(f"{markdown}\n\n_{CAVEAT}_\n", "llm", removed)
    return CommitteeReport(template_report(results, clarifications), "template")


def verify_citations(text: str, case: Case) -> tuple[str, int]:
    """Remove [bid:passage] citations that do not name a real passage."""
    known = {(b.id, p.id) for b in case.bids for p in b.passages}
    removed = 0

    def keep(match: re.Match) -> str:
        nonlocal removed
        if (match.group(1), match.group(2)) in known:
            return match.group(0)
        removed += 1
        return ""
    return CITATION.sub(keep, text), removed


def template_report(results: list[BidResult], clarifications: list[Clarification]) -> str:
    lines = ["## Ranking", ""]
    lines += [f"{r.rank}. {r.bid.name}: {r.score:g} / 100 ({r.counts['full']} fully met, {r.counts['partial']} "
              f"partially met, {r.counts['absent']} not addressed)" for r in results]
    for r in results:
        weak = [f for f in r.findings if f.grade != "full"]
        lines += ["", f"## {r.bid.name}", ""]
        lines += [f"- {f.requirement.id} {f.requirement.title}: {f.grade} "
                  f"({', '.join(f'[{r.bid.id}:{e.passage.id}]' for e in f.evidence) or 'no supporting passage'})"
                  for f in weak] or ["- Every requirement is fully met."]
    asks = [c for c in clarifications if c.risk_level == "high"]
    names = {r.bid.id: r.bid.name for r in results}
    if asks:
        lines += ["", "## High-risk clarifications", ""]
        lines += [f"- {names.get(c.bid_id, c.bid_id)}, {c.requirement_id}: {c.questions[0].text}" for c in asks]
    lines += ["", f"_{CAVEAT}_", ""]
    return "\n".join(lines)


def _messages(results: list[BidResult], clarifications: list[Clarification], findings: list[AgentFinding]) -> list[dict]:
    blocks = []
    for r in results:
        grades = "\n".join(
            f"- {f.requirement.id} {f.requirement.title}: {f.grade}"
            + (f" (evidence {', '.join(f'[{r.bid.id}:{e.passage.id}]' for e in f.evidence)})" if f.evidence else "")
            + (f". {f.summary}" if f.summary else "")
            for f in r.findings)
        blocks.append(f"{r.bid.name} ({r.bid.id}): {r.score} / 100, rank {r.rank}\n{grades}")
    asks = "\n".join(f"- {c.bid_id} {c.requirement_id} [{c.risk_level}]: {c.gap}" for c in clarifications) or "- none"
    checks = "\n".join(f"- {f.bid_id} {f.kind} ({f.severity}): {f.statement} "
                       + " ".join(f"[{f.bid_id}:{p}]" for p in f.passage_ids) for f in findings) or "- none"
    prompt = (f"Evaluation results:\n\n" + "\n\n".join(blocks)
              + f"\n\nOpen clarifications:\n{asks}\n\nCross-check findings:\n{checks}\n\n"
              "Write the briefing in Markdown with these sections: ## Summary (the ranking in two or three sentences), "
              "## Bidder assessments (strengths and weaknesses of each bidder with citations), ## Key risks, "
              "## Clarifications to request. Keep it under 600 words.")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
