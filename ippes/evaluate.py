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

from ippes.assessment import RuleAssessor, evaluate
from ippes.benchmark import retrieval_benchmark
from ippes.case import ROOT, Case, load_case
from ippes.judge import LlmAssessor
from ippes.llm import LLM_MODEL, default_chat
from ippes.metrics import classification_report, cohen_kappa, kendall_tau, mean, paired_randomization_test
from ippes.models import CACHE_DIR, EMBEDDING_MODEL, RERANK_MODEL, ModelUnavailable, default_embedder, default_reranker
from ippes.ontology import Ontology
from ippes.retrieval import METHODS, PIPELINE, Retriever
from ippes.scoring import weighted_score
from ippes.vectorstore import VectorStore

EVALUATION = ROOT / "evaluation"
SETTINGS = ("rubric", "reworded")


def load_variants(path: Path = EVALUATION / "query_variants.json") -> dict[str, list[str]]:
    return {k: v for k, v in json.loads(path.read_text(encoding="utf-8")).items() if not k.startswith("_")}


def run_benchmark(case: Case, ontology: Ontology, cache_dir: Path = CACHE_DIR, live: bool = False) -> dict:
    embedder, reranker = default_embedder(cache_dir, live), default_reranker(cache_dir, live)
    chat = default_chat(cache_dir, live)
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
        rules_assessor = RuleAssessor(Retriever(ontology, "bm25+concept"))
        rules = evaluate(case.bids, case.rubric, rules_assessor)
        assessment = {"rules": assessment_report(case, rules)}
        judged = _judge(case, LlmAssessor(Retriever(ontology, PIPELINE, store=store, reranker=reranker), chat,
                                          fallback=rules_assessor))
        if judged:
            assessment["llm"] = {**assessment_report(case, judged), **_judge_notes(rules, judged)}
        else:
            unavailable.append("llm judge")
    finally:
        store.drop()
        for cache in (embedder.cache, reranker.cache, chat.cache):
            cache.save()
    return {
        "models": {"embedding": EMBEDDING_MODEL, "reranker": RERANK_MODEL, "llm": LLM_MODEL},
        "retrieval": retrieval,
        "significance": _significance(per_query),
        "unavailable": unavailable,
        "assessment": assessment,
        "per_query": per_query,
    }


def _judge(case: Case, assessor: LlmAssessor):
    """The LLM judge's results, or None when its replies (or the pipeline's model outputs) are missing."""
    try:
        results = evaluate(case.bids, case.rubric, assessor)
    except ModelUnavailable:
        return None
    judged = [f for r in results for f in r.findings if f.assessor == "llm"]
    return results if judged else None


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


def _significance(per_query: list[dict], baseline: str = "bm25", measure: str = "MAP") -> dict:
    """Paired randomization p-values for each method against BM25, per query setting."""
    result = {}
    for setting in SETTINGS:
        rows = [q for q in per_query if q["setting"] == setting]
        base = [q[measure] for q in rows if q["method"] == baseline]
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
        lines += [f"## Retrieval: {title}", "", "| Method | " + " | ".join(names) + " | p (MAP vs BM25) |",
                  "|---" * (len(names) + 2) + "|"]
        for method, values in methods.items():
            p = results["significance"][setting].get(method, "")
            lines.append(f"| {method} | " + " | ".join(f"{values[n]:.4f}" for n in names) + f" | {p} |")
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
    lines += ["", "| Bid | Reference | " + " | ".join(results["assessment"]) + " |",
              "|---|---|" + "---|" * len(results["assessment"])]
    first = next(iter(results["assessment"].values()))
    for bid, reference in first["reference_scores"].items():
        lines.append(f"| {bid} | {reference} | " + " | ".join(str(a["scores"][bid]) for a in results["assessment"].values()) + " |")
    return "\n".join(lines) + "\n"


def write(results: dict, directory: Path = EVALUATION) -> None:
    stored = {k: v for k, v in results.items() if k != "per_query"}
    (directory / "results.json").write_text(json.dumps(stored, indent=2) + "\n", encoding="utf-8")
    (directory / "results.md").write_text(markdown(results), encoding="utf-8")
    with open(directory / "retrieval_per_query.csv", "w", newline="", encoding="utf-8") as handle:
        if results["per_query"]:
            writer = csv.DictWriter(handle, fieldnames=list(results["per_query"][0]))
            writer.writeheader()
            writer.writerows(results["per_query"])


def main(argv: list[str]) -> int:
    results = run_benchmark(load_case(), Ontology.load())
    if "--write" in argv:
        write(results)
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
