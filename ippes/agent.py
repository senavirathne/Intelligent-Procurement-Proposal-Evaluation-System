"""Agentic cross-check: DeepSeek uses retrieval tools to verify one bidder's claims.

The agent decides which searches to run across the proposals, reads the automatic
assessment, and records findings that must cite passages of the bid under review. The
run is bounded by a step limit and every tool call is kept as an audit trace.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass

from ippes.assessment import BidResult
from ippes.case import Bid, Case
from ippes.llm import ChatModel
from ippes.models import ModelUnavailable
from ippes.retrieval import Retriever

FINDING_KINDS = ("contradiction", "unsupported_claim", "pending_document", "outlier", "inconsistency")
SEVERITIES = ("high", "medium", "low")
PENDING = re.compile(
    r"\b(pending|to follow|can be requested|yet to|awaiting|not yet)\b"
    r"|\b(?:photographs?|certificates?|documents?|cop(?:y|ies)|records?|statements?)\b[^.]{0,40}\bon request\b",
    re.IGNORECASE)

SYSTEM = """You are an audit agent supporting a public procurement evaluation committee. Cross-check the claims in one bidder's proposal against the RFP requirements, the automatic assessment and the other proposals.
Look for:
1. contradiction: two passages of the same bid that conflict, such as a fixed price and a surcharge clause.
2. unsupported_claim: a claim the assessment accepted that no document or detail supports.
3. pending_document: a document that is pending, on request or still to follow.
4. outlier: a figure far out of line with the other bids, such as a much lower price.
5. inconsistency: names, dates or amounts that do not agree.
Search before you record. Record each finding with record_finding, citing passage ids of the bidder under review only. Do not record a finding you cannot cite. When you have checked the important requirements, reply with a two-sentence summary and no tool call."""


@dataclass(frozen=True)
class AgentFinding:
    bid_id: str
    kind: str
    requirement_id: str | None
    passage_ids: tuple[str, ...]
    statement: str
    severity: str
    source: str


@dataclass(frozen=True)
class Step:
    tool: str
    arguments: dict
    result: str


@dataclass(frozen=True)
class AgentRun:
    bid_id: str
    status: str
    steps: tuple[Step, ...]
    findings: tuple[AgentFinding, ...]
    summary: str


class CrossCheckAgent:
    def __init__(self, chat: ChatModel, retriever: Retriever, case: Case, results: list[BidResult], max_steps: int = 14):
        self.chat, self.retriever, self.case, self.max_steps = chat, retriever, case, max_steps
        self.results = {r.bid.id: r for r in results}
        self.indexes = {b.id: retriever.index(b) for b in case.bids}
        self.tools = _tools([b.id for b in case.bids], [r.id for r in case.rubric.requirements])

    def run(self, bid_id: str) -> AgentRun:
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": self._briefing(bid_id)}]
        steps, findings = [], []
        while len(steps) < self.max_steps:
            try:
                reply = self.chat.complete(messages, tools=self.tools)
            except ModelUnavailable:
                return AgentRun(bid_id, "unavailable", tuple(steps), (), "")
            calls = reply["tool_calls"]
            if not calls:
                return AgentRun(bid_id, "complete", tuple(steps), tuple(findings), (reply["content"] or "").strip())
            messages.append({"role": "assistant", "content": reply["content"], "tool_calls": [
                {"id": c["id"], "type": "function", "function": {"name": c["name"], "arguments": c["arguments"]}}
                for c in calls]})
            for c in calls:
                arguments = _arguments(c["arguments"])
                result = self._execute(bid_id, c["name"], arguments, findings)
                steps.append(Step(c["name"], arguments, result))
                messages.append({"role": "tool", "tool_call_id": c["id"], "content": result})
        return AgentRun(bid_id, "step limit", tuple(steps), tuple(findings), "")

    def _briefing(self, bid_id: str) -> str:
        bid = self.case.bid(bid_id)
        others = ", ".join(f"{b.name} ({b.id})" for b in self.case.bids if b.id != bid_id)
        grades = "\n".join(f"- {f.requirement.id} {f.requirement.title} ({f.requirement.weight} pts): {f.grade}"
                           for f in self.results[bid_id].findings)
        return (f"Bidder under review: {bid.name} (bid_id {bid.id}).\nOther bidders: {others}.\n"
                f"Automatic assessment by requirement:\n{grades}\n"
                f"You may make at most {self.max_steps} tool calls.")

    def _execute(self, bid_id: str, tool: str, arguments: dict, findings: list[AgentFinding]) -> str:
        if tool == "search_bid":
            index = self.indexes.get(arguments.get("bid_id"))
            if index is None or not arguments.get("query"):
                return "Error: give a known bid_id and a query."
            hits = self.retriever.search(index, str(arguments["query"]), k=4)
            return json.dumps([{"id": h.passage.id, "page": h.passage.page, "text": h.passage.text} for h in hits])
        if tool == "get_assessment":
            result = self.results.get(arguments.get("bid_id"))
            ids = {f.requirement.id for f in result.findings} if result else set()
            if arguments.get("requirement_id") not in ids:
                return "Error: give a known bid_id and requirement_id."
            f = result.finding(arguments["requirement_id"])
            return json.dumps({"grade": f.grade, "covered": f.covered, "missing": f.missing,
                               "evidence": [e.passage.id for e in f.evidence],
                               "qualifications": [[p.id, reason] for p, reason in f.alerts]})
        if tool == "record_finding":
            return self._record(bid_id, arguments, findings)
        return f"Error: unknown tool {tool}."

    def _record(self, bid_id: str, arguments: dict, findings: list[AgentFinding]) -> str:
        known = {p.id for p in self.case.bid(bid_id).passages}
        passage_ids = tuple(str(p) for p in arguments.get("passage_ids") or [])
        unknown = [p for p in passage_ids if p not in known]
        statement = str(arguments.get("statement") or "").strip()
        if not passage_ids or unknown or not statement:
            return f"Rejected: cite passages of {bid_id} ({', '.join(sorted(known))}); unknown {unknown or 'none'}."
        requirement_id = arguments.get("requirement_id")
        finding = AgentFinding(
            bid_id=bid_id,
            kind=arguments.get("kind") if arguments.get("kind") in FINDING_KINDS else "inconsistency",
            requirement_id=requirement_id if requirement_id in {f.requirement.id for f in self.results[bid_id].findings} else None,
            passage_ids=passage_ids, statement=statement[:500],
            severity=arguments.get("severity") if arguments.get("severity") in SEVERITIES else "medium",
            source="agent",
        )
        if finding not in findings:
            findings.append(finding)
        return "Recorded."


def rule_cross_check(bid: Bid, result: BidResult) -> list[AgentFinding]:
    """Deterministic baseline: qualified commitments and pending documents."""
    findings = []
    for f in result.findings:
        supported = [e.passage.id for e in f.evidence if e.matched]
        qualified = [e.passage.id for e in f.evidence if e.alerts]
        if supported and qualified:
            findings.append(AgentFinding(
                bid.id, "contradiction", f.requirement.id, tuple(dict.fromkeys(supported + qualified)),
                f"{f.requirement.title}: the offer is qualified ({'; '.join(r for _, r in f.alerts)}).",
                "high" if f.requirement.weight >= 8 else "medium", "rules"))
    owner = {e.passage.id: f.requirement.id for f in result.findings for e in f.evidence}
    for p in bid.passages:
        match = PENDING.search(p.text)
        if match:
            findings.append(AgentFinding(
                bid.id, "pending_document", owner.get(p.id), (p.id,),
                f"Page {p.page} says a document or approval is '{match.group(0)}'.", "medium", "rules"))
    return findings


def _arguments(raw: str) -> dict:
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return {}
    return value if isinstance(value, dict) else {}


def _tools(bid_ids: list[str], requirement_ids: list[str]) -> list[dict]:
    def function(name, description, properties, required):
        return {"type": "function", "function": {"name": name, "description": description, "parameters": {
            "type": "object", "properties": properties, "required": required}}}
    bid = {"type": "string", "enum": bid_ids}
    requirement = {"type": "string", "enum": requirement_ids}
    return [
        function("search_bid", "Search one bid's passages. Returns the four best passages with ids and pages.",
                 {"bid_id": bid, "query": {"type": "string"}}, ["bid_id", "query"]),
        function("get_assessment", "The automatic grade, supported and missing conditions and evidence for one requirement of one bid.",
                 {"bid_id": bid, "requirement_id": requirement}, ["bid_id", "requirement_id"]),
        function("record_finding", "Record a cross-check finding about the bidder under review.",
                 {"kind": {"type": "string", "enum": list(FINDING_KINDS)},
                  "requirement_id": {"type": ["string", "null"], "enum": [*requirement_ids, None]},
                  "passage_ids": {"type": "array", "items": {"type": "string"}},
                  "statement": {"type": "string"},
                  "severity": {"type": "string", "enum": list(SEVERITIES)}},
                 ["kind", "passage_ids", "statement", "severity"]),
    ]
