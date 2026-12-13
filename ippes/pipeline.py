"""End-to-end evaluation: retrieval, grading, clarifications, cross-checks and the committee briefing.

The dashboard, the benchmark and precompute all run this code, so they send identical
model requests and share one cache.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from ippes.agent import AgentFinding, AgentRun, CrossCheckAgent, rule_cross_check
from ippes.assessment import BidResult, RuleAssessor, ranked
from ippes.case import Bid, Case
from ippes.clarify import Clarification, ClarificationWriter
from ippes.judge import LlmAssessor
from ippes.llm import ChatModel, default_chat
from ippes.models import CACHE_DIR, Embedder, ModelUnavailable, Reranker, default_embedder, default_reranker
from ippes.ontology import Ontology
from ippes.report import CommitteeReport, committee_report
from ippes.retrieval import PIPELINE, Retriever
from ippes.vectorstore import VectorStore


@dataclass
class Models:
    embedder: Embedder
    reranker: Reranker
    chat: ChatModel

    @classmethod
    def default(cls, cache_dir: Path = CACHE_DIR, live: bool = True) -> Models:
        return cls(default_embedder(cache_dir, live), default_reranker(cache_dir, live), default_chat(cache_dir, live))

    def save(self) -> None:
        for cache in (self.embedder.cache, self.reranker.cache, self.chat.cache):
            cache.save()


@dataclass(frozen=True)
class Evaluation:
    case: Case
    method: str
    results: list[BidResult]
    clarifications: list[Clarification]
    agent_runs: dict[str, AgentRun]
    rule_checks: list[AgentFinding]
    report: CommitteeReport
    lexical_bids: frozenset[str] = field(default_factory=frozenset)

    def result(self, bid_id: str) -> BidResult:
        return next(r for r in self.results if r.bid.id == bid_id)

    def clarification(self, bid_id: str, requirement_id: str) -> Clarification | None:
        return next((c for c in self.clarifications if (c.bid_id, c.requirement_id) == (bid_id, requirement_id)), None)

    def cross_check_findings(self, bid_id: str | None = None) -> list[AgentFinding]:
        found = [f for run in self.agent_runs.values() for f in run.findings] + self.rule_checks
        return [f for f in found if bid_id in (None, f.bid_id)]


class Evaluator:
    def __init__(self, ontology: Ontology, models: Models, namespace: str = "pipeline"):
        self.models = models
        self.pipeline = Retriever(ontology, PIPELINE, store=VectorStore(models.embedder, namespace),
                                  reranker=models.reranker)
        self.lexical = Retriever(ontology, "bm25+expansion")
        self.rules = RuleAssessor(Retriever(ontology, "bm25+concept"))
        self.writer = ClarificationWriter(models.chat)

    def evaluate(self, case: Case, cross_check: bool = True) -> Evaluation:
        results, lexical = [], set()
        for bid in case.bids:
            result, used_lexical = self._assess(bid, case)
            results.append(result)
            if used_lexical:
                lexical.add(bid.id)
        results = ranked(results)
        clarifications = self._clarify(case, results)
        runs = self._cross_check(case, results) if cross_check else {}
        rule_checks = [f for r in results for f in rule_cross_check(r.bid, r)]
        agent_findings = [f for run in runs.values() for f in run.findings]
        report = committee_report(case, results, clarifications, agent_findings + rule_checks, self.models.chat)
        return Evaluation(case, PIPELINE, results, clarifications, runs, rule_checks, report, frozenset(lexical))

    def add_bid(self, evaluation: Evaluation, bid: Bid) -> Evaluation:
        """Assess an imported bid alongside the others. Its cross-check runs only on request."""
        case = replace(evaluation.case, bids=(*evaluation.case.bids, bid))
        result, used_lexical = self._assess(bid, case)
        results = ranked([*evaluation.results, result])
        clarifications = self._clarify(case, [result]) + evaluation.clarifications
        return replace(
            evaluation, case=case, results=results,
            clarifications=sorted(clarifications, key=lambda c: -c.points_at_stake),
            agent_runs={**evaluation.agent_runs, bid.id: AgentRun(bid.id, "not run", (), (), "")},
            rule_checks=evaluation.rule_checks + rule_cross_check(bid, result),
            lexical_bids=evaluation.lexical_bids | ({bid.id} if used_lexical else set()),
        )

    def cross_check(self, evaluation: Evaluation, bid_id: str) -> Evaluation:
        run = self._run(self._agent(evaluation.case, evaluation.results), bid_id)
        return replace(evaluation, agent_runs={**evaluation.agent_runs, bid_id: run})

    def _assess(self, bid: Bid, case: Case) -> tuple[BidResult, bool]:
        """Grade with the hybrid pipeline, or with lexical retrieval when embeddings are unavailable."""
        for retriever, lexical in ((self.pipeline, False), (self.lexical, True)):
            try:
                findings = LlmAssessor(retriever, self.models.chat, fallback=self.rules).assess_bid(bid, case.rubric)
                return BidResult(bid=bid, findings=tuple(findings)), lexical
            except ModelUnavailable:
                continue
        raise ModelUnavailable("Neither retrieval path is available")

    def _clarify(self, case: Case, results: list[BidResult]) -> list[Clarification]:
        drafts = []
        for r in results:
            others = [b.name for b in case.bids if b.id != r.bid.id]
            drafts += [self.writer.draft(f, r.bid, others) for f in r.findings]
        return sorted((d for d in drafts if d), key=lambda c: -c.points_at_stake)

    def _cross_check(self, case: Case, results: list[BidResult]) -> dict[str, AgentRun]:
        try:
            agent = self._agent(case, results)
        except ModelUnavailable:
            return {b.id: AgentRun(b.id, "unavailable", (), (), "") for b in case.bids}
        return {b.id: self._run(agent, b.id) for b in case.bids}

    @staticmethod
    def _run(agent: CrossCheckAgent, bid_id: str) -> AgentRun:
        try:
            return agent.run(bid_id)
        except ModelUnavailable:
            return AgentRun(bid_id, "unavailable", (), (), "")

    def _agent(self, case: Case, results: list[BidResult]) -> CrossCheckAgent:
        try:
            return CrossCheckAgent(self.models.chat, self.pipeline, case, results)
        except ModelUnavailable:
            return CrossCheckAgent(self.models.chat, self.lexical, case, results)
