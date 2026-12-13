"""Offline benchmark: retrieval ablation and grading accuracy against evaluation/judgments.json.

    python -m ippes.evaluate            print the summary
    python -m ippes.evaluate --write    update evaluation/results.json, results.md and per-query CSV
    python -m ippes.evaluate --check    fail if the stored results differ from a fresh run

Model outputs are replayed from data/model-cache. Methods whose outputs are not cached are
listed under "unavailable" until `python -m ippes.precompute` fills the cache.
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from ippes.assessment import evaluate
from ippes.benchmark import retrieval_benchmark
from ippes.case import ROOT, Case, load_case
from ippes.llm import LLM_MODEL
from ippes.metrics import classification_report, cohen_kappa, kendall_tau, mean, paired_randomization_test
from ippes.models import CACHE_DIR, EMBEDDING_MODEL, RERANK_MODEL, ModelUnavailable
from ippes.ontology import Ontology
from ippes.pipeline import Evaluation, Evaluator, Models
from ippes.retrieval import METHODS, PIPELINE, Retriever
from ippes.scoring import weighted_score
from ippes.vectorstore import VectorStore

EVALUATION = ROOT / "evaluation"
SETTINGS = ("rubric", "reworded")


def load_variants(path: Path = EVALUATION / "query_variants.json") -> dict[str, list[str]]:
    return {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def load_known_issues(path: Path = EVALUATION / "known_issues.json") -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))["issues"]


def run_benchmark(case: Case, ontology: Ontology, cache_dir: Path = CACHE_DIR, live: bool = False) -> tuple[dict, Evaluation]:
    """The benchmark results, and the pipeline evaluation they describe."""
    models = Models.default(cache_dir, live)
    embedder, reranker = models.embedder, models.reranker
    store = VectorStore(embedder, namespace="benchmark")
    variants = load_variants()
    retrieval = {setting: {} for setting in SETTINGS}
    per_query, unavailable = [], []
    try:
        for name in METHODS:
            retriever = Retriever(ontology, name, store=store, reranker=reranker)
            try:
                runs = {s: retrieval_benchmark(case, retriever, variants if s == "reworded" else None) for s in SETTINGS}
            except ModelUnavailable:
                unavailable.append(name)
                continue
            for setting, run in runs.items():
                retrieval[setting][name] = _rounded(run["mean"])
                per_query += [{"setting": setting, "method": name, **_row(q)} for q in run["queries"]]
        evaluator = Evaluator(ontology, models, namespace="benchmark-pipeline")
        evaluation = evaluator.evaluate(case)
        rules = evaluate(case.bids, case.rubric, evaluator.rules)
        assessment = {"rules": assessment_report(case, rules)}
        if any(f.assessor == "llm" for r in evaluation.results for f in r.findings):
            assessment["llm"] = {**assessment_report(case, evaluation.results), **_judge_notes(rules, evaluation.results)}
        else:
            unavailable.append("llm judge")
        if not any(run.status == "complete" for run in evaluation.agent_runs.values()):
            unavailable.append("agent")
    finally:
        store.drop()
        models.save()
    results = {
        "models": {"embedding": EMBEDDING_MODEL, "reranker": RERANK_MODEL, "llm": LLM_MODEL, "pipeline": PIPELINE},
        "retrieval": retrieval,
        "significance": {"vs_bm25": _significance(per_query, "bm25"), "vs_pipeline": _significance(per_query, PIPELINE)},
        "unavailable": unavailable,
        "assessment": assessment,
        "clarifications": clarification_report(evaluation),
        "cross_check": cross_check_report(evaluation, load_known_issues()),
        "committee_report": evaluation.report.source,
        "per_query": per_query,
    }
    return results, evaluation


def clarification_report(evaluation: Evaluation) -> dict:
    questions = [(c, q) for c in evaluation.clarifications for q in c.questions]
    names = {b.id: b.name for b in evaluation.case.bids}
    leaks = sum(any(name.lower() in q.text.lower() for bid, name in names.items() if bid != c.bid_id) for c, q in questions)
    return {
        "count": len(evaluation.clarifications),
        "by_source": _tally(c.source for c in evaluation.clarifications),
        "by_risk": _tally(c.risk_level for c in evaluation.clarifications),
        "questions": len(questions),
        "questions_citing_the_bid": sum(bool(q.cites) for _, q in questions),
        "questions_naming_another_bidder": leaks,
    }


def cross_check_report(evaluation: Evaluation, issues: list[dict]) -> dict:
    findings = evaluation.cross_check_findings()
    report = {"runs": {bid: {"status": run.status, "steps": len(run.steps), "findings": len(run.findings)}
                       for bid, run in evaluation.agent_runs.items()}}
    for source in ("agent", "rules"):
        own = [f for f in findings if f.source == source]
        found = [i for i in issues if any(f.bid_id == i["bid"] and set(f.passage_ids) & set(i["passages"]) for f in own)]
        matching = [f for f in own if any(f.bid_id == i["bid"] and set(f.passage_ids) & set(i["passages"]) for i in issues)]
        report[source] = {
            "findings": len(own), "issues_found": len(found), "issues": len(issues),
            "recall": round(len(found) / len(issues), 4),
            "findings_matching_an_issue": len(matching),
            "missed": [i["issue"] for i in issues if i not in found],
        }
    return report


def _tally(values) -> dict[str, int]:
    tally = {}
    for v in values:
        tally[v] = tally.get(v, 0) + 1
    return dict(sorted(tally.items()))


def _judge_notes(rules, judged) -> dict:
    rule_grades = {(f.bid_id, f.requirement.id): f.grade for r in rules for f in r.findings}
    findings = [f for r in judged for f in r.findings]
    return {
        "fallbacks": sum(f.assessor != "llm" for f in findings),
        "ungrounded_citations": sum(f.ungrounded for f in findings),
        "kappa_with_rules": round(cohen_kappa([rule_grades[(f.bid_id, f.requirement.id)] for f in findings],
                                              [f.grade for f in findings]), 4),
    }


def assessment_report(case: Case, results) -> dict:
    findings = [f for r in results for f in r.findings]
    reference = [case.judgment(f.bid_id, f.requirement.id).grade for f in findings]
    report = classification_report(reference, [f.grade for f in findings])
    weights = {r.id: r.weight for r in case.rubric.requirements}
    scores = {r.bid.id: r.score for r in results}
    reference_scores = {
        bid.id: weighted_score({j.requirement_id: j.grade for j in case.judgments if j.bid_id == bid.id}, weights)
        for bid in case.bids}
    ids = list(scores)
    return {
        "accuracy": round(report["accuracy"], 4),
        "macro_f1": round(report["macro_f1"], 4),
        "confusion": report["confusion"],
        "scores": scores,
        "reference_scores": reference_scores,
        "score_mae": round(mean([abs(scores[b] - reference_scores[b]) for b in ids]), 4),
        "kendall_tau": round(kendall_tau([scores[b] for b in ids], [reference_scores[b] for b in ids]), 4),
        "errors": [{"bid": f.bid_id, "requirement": f.requirement.id, "predicted": f.grade, "reference": g}
                   for f, g in zip(findings, reference) if f.grade != g],
    }


def _significance(per_query: list[dict], baseline: str, measure: str = "MAP") -> dict:
    """Paired randomization p-values for each method against a baseline, per query setting."""
    result = {}
    for setting in SETTINGS:
        rows = [q for q in per_query if q["setting"] == setting]
        base = [q[measure] for q in rows if q["method"] == baseline]
        if not base:
            continue
        result[setting] = {
            method: round(paired_randomization_test([q[measure] for q in rows if q["method"] == method], base), 4)
            for method in dict.fromkeys(q["method"] for q in rows) if method != baseline}
    return result


def _row(query: dict) -> dict:
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in query.items() if k not in ("ranking", "relevant")}


def _rounded(values: dict) -> dict:
    return {k: round(v, 4) for k, v in values.items()}


def markdown(results: dict) -> str:
    models = results["models"]
    lines = ["# Benchmark results", "",
             f"Embedding `{models['embedding']}`, re-ranker `{models['reranker']}`, LLM `{models['llm']}`.", ""]
    for setting, title in (("rubric", "Rubric wording (30 queries)"), ("reworded", "Reworded queries (60 queries)")):
        methods = results["retrieval"][setting]
        if not methods:
            continue
        names = list(next(iter(methods.values())))
        lines += [f"## Retrieval: {title}", "",
                  "| Method | " + " | ".join(names) + f" | p vs BM25 | p vs {PIPELINE} |", "|---" * (len(names) + 3) + "|"]
        for method, values in methods.items():
            p_bm25 = results["significance"]["vs_bm25"].get(setting, {}).get(method, "")
            p_pipeline = results["significance"]["vs_pipeline"].get(setting, {}).get(method, "")
            lines.append(f"| {method} | " + " | ".join(f"{values[n]:.4f}" for n in names) + f" | {p_bm25} | {p_pipeline} |")
        lines.append("")
    if results["unavailable"]:
        lines += ["Not yet cached: " + ", ".join(results["unavailable"]), ""]
    lines += ["## Grading against the reference", "", "| Assessor | Accuracy | Macro F1 | Score MAE | Kendall tau |",
              "|---|---|---|---|---|"]
    for name, a in results["assessment"].items():
        lines.append(f"| {name} | {a['accuracy']:.4f} | {a['macro_f1']:.4f} | {a['score_mae']} | {a['kendall_tau']} |")
    llm = results["assessment"].get("llm")
    if llm:
        lines += ["", f"LLM judge: {llm['fallbacks']} fallbacks to rules, {llm['ungrounded_citations']} ungrounded "
                      f"citations rejected, Cohen's kappa with rules {llm['kappa_with_rules']}."]
        if llm["errors"]:
            lines += ["", "| Bid | Requirement | LLM grade | Reference |", "|---|---|---|---|"]
            lines += [f"| {e['bid']} | {e['requirement']} | {e['predicted']} | {e['reference']} |" for e in llm["errors"]]
    c = results["clarifications"]
    lines += ["", "## Clarifications", "",
              f"{c['count']} drafted ({', '.join(f'{k}: {v}' for k, v in c['by_source'].items())}); risk "
              f"{', '.join(f'{k}: {v}' for k, v in c['by_risk'].items())}. {c['questions_citing_the_bid']} of "
              f"{c['questions']} questions cite the bid's own passages; {c['questions_naming_another_bidder']} name another bidder."]
    x = results["cross_check"]
    lines += ["", "## Cross-check against known issues", "", "| Source | Findings | Issues found | Recall | Findings matching an issue |",
              "|---|---|---|---|---|"]
    lines += [f"| {s} | {x[s]['findings']} | {x[s]['issues_found']} / {x[s]['issues']} | {x[s]['recall']} | "
              f"{x[s]['findings_matching_an_issue']} |" for s in ("agent", "rules")]
    lines += ["", "Agent runs: " + ", ".join(f"{bid} {r['status']} ({r['steps']} steps)" for bid, r in x["runs"].items())]
    llm = results["assessment"].get("llm")
    if llm:
        lines += ["", f"LLM judge: {llm['fallbacks']} fallbacks to rules, {llm['ungrounded_citations']} ungrounded "
                      f"citations rejected, Cohen's kappa with rules {llm['kappa_with_rules']}."]
        if llm["errors"]:
            lines += ["", "| Bid | Requirement | LLM grade | Reference |", "|---|---|---|---|"]
            lines += [f"| {e['bid']} | {e['requirement']} | {e['predicted']} | {e['reference']} |" for e in llm["errors"]]
    c = results["clarifications"]
    lines += ["", "## Clarifications", "",
              f"{c['count']} drafted ({', '.join(f'{k}: {v}' for k, v in c['by_source'].items())}); risk "
              f"{', '.join(f'{k}: {v}' for k, v in c['by_risk'].items())}. {c['questions_citing_the_bid']} of "
              f"{c['questions']} questions cite the bid's own passages; {c['questions_naming_another_bidder']} name another bidder."]
    x = results["cross_check"]
    lines += ["", "## Cross-check against known issues", "", "| Source | Findings | Issues found | Recall | Findings matching an issue |",
              "|---|---|---|---|---|"]
    lines += [f"| {s} | {x[s]['findings']} | {x[s]['issues_found']} / {x[s]['issues']} | {x[s]['recall']} | "
              f"{x[s]['findings_matching_an_issue']} |" for s in ("agent", "rules")]
    lines += ["", "Agent runs: " + ", ".join(f"{bid} {r['status']} ({r['steps']} steps)" for bid, r in x["runs"].items())]
    lines += ["", "| Bid | Reference | " + " | ".join(results["assessment"]) + " |",
              "|---|---|" + "---|" * len(results["assessment"])]
    first = next(iter(results["assessment"].values()))
    for bid, reference in first["reference_scores"].items():
        lines.append(f"| {bid} | {reference} | " + " | ".join(str(a["scores"][bid]) for a in results["assessment"].values()) + " |")
    return "\n".join(lines) + "\n"


def write(results: dict, evaluation: Evaluation, directory: Path = EVALUATION) -> None:
    stored = {k: v for k, v in results.items() if k != "per_query"}
    (directory / "results.json").write_text(json.dumps(stored, indent=2) + "\n", encoding="utf-8")
    (directory / "results.md").write_text(markdown(results), encoding="utf-8")
    (directory / "committee_report.md").write_text(evaluation.report.markdown, encoding="utf-8")
    _write_csv(directory / "retrieval_per_query.csv", results["per_query"])
    _write_csv(directory / "clarification_review.csv", [
        {"bid": c.bid_id, "requirement": c.requirement_id, "source": c.source, "risk": c.risk_level, "gap": c.gap,
         "question": q.text, "cites": " ".join(q.cites), "factual_support_1to5": "", "specificity_1to5": "",
         "neutrality_1to5": "", "answerability_1to5": "", "reviewer_note": ""}
        for c in evaluation.clarifications for q in c.questions])
    _write_csv(directory / "cross_check_findings.csv", [
        {"bid": f.bid_id, "source": f.source, "kind": f.kind, "severity": f.severity, "requirement": f.requirement_id or "",
         "passages": " ".join(f.passage_ids), "statement": f.statement}
        for f in evaluation.cross_check_findings()])


def _write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        if rows:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def main(argv: list[str]) -> int:
    results, evaluation = run_benchmark(load_case(), Ontology.load())
    if "--write" in argv:
        write(results, evaluation)
    elif "--check" in argv:
        stored = json.loads((EVALUATION / "results.json").read_text(encoding="utf-8"))
        fresh = json.loads(json.dumps({k: v for k, v in results.items() if k != "per_query"}))
        if stored != fresh:
            print("Stored results differ from a fresh run. Run python -m ippes.evaluate --write.")
            return 1
        print("Stored results reproduced.")
    else:
        print(markdown(results))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
