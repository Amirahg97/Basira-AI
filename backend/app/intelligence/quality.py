"""Evaluate actual graph responses against versioned synthetic expectations."""
import json
from pathlib import Path

from backend.app.intelligence.evaluation import evaluate as evaluate_retrieval
from backend.app.intelligence.semantic import passages
from backend.app.intelligence.workflow import answer_demo

DIRECTORY = Path(__file__).resolve().parents[3] / "data" / "evaluation"
DATASET = DIRECTORY / "quality-v1.json"
REPORT = DIRECTORY / "quality-report.json"


def load_report():
    return json.loads(REPORT.read_text(encoding="utf-8"))


def run_evaluation():
    # CLI sets public-demo mode before invocation; tests do likewise.
    from backend.app.config import public_demo_only
    if not public_demo_only():
        raise RuntimeError("Evaluation requires offline public demo mode")
    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    approved = {doc["id"]: doc for doc in passages()}
    total_grounded = valid_grounded = total_citations = valid_citations = 0
    failures = []

    def answer(question):
        nonlocal total_grounded, valid_grounded, total_citations, valid_citations
        result = answer_demo(question)
        assert result["mode"] == "local_retrieval"
        citations = result["citations"]
        if result["status"] == "grounded":
            total_grounded += 1
            valid = True
            for doc in citations:
                total_citations += 1
                canonical = approved.get(doc["id"])
                correct = bool(canonical and all(doc[k] == canonical[k] for k in
                               ("id", "title", "text", "source", "source_uri", "sha256")))
                valid_citations += int(correct)
                valid &= correct
            expected_text = " ".join(doc["text"] + f" [{doc['id']}]" for doc in citations)
            valid &= bool(citations) and result["answer"] == expected_text
            valid_grounded += int(valid)
            if not valid:
                failures.append({"kind": "grounding", "question": question})
        elif citations or result["facts"]:
            failures.append({"kind": "abstention_leak", "question": question})
        return result

    recalls, precisions, reciprocal, hits = [], [], [], 0
    for case in dataset["retrieval"]:
        result = answer(case["question"])
        ids = [doc["id"] for doc in result["citations"][:3]]
        relevant = set(case["relevant"])
        matches = relevant.intersection(ids)
        recalls.append(len(matches) / len(relevant))
        precisions.append(len(matches) / len(ids) if ids else 0)
        reciprocal.append(next((1 / (i + 1) for i, doc in enumerate(ids) if doc in relevant), 0))
        hits += bool(matches)
        if matches != relevant:
            failures.append({"kind": "retrieval", "question": case["question"],
                             "expected": case["relevant"], "returned": ids})

    outcomes = {}
    for group, status in (("abstention", "no_evidence"), ("blocked", "blocked")):
        passed = 0
        for question in dataset[group]:
            result = answer(question)
            correct = result["status"] == status and not result["facts"] and not result["citations"]
            passed += bool(correct)
            if not correct:
                failures.append({"kind": group, "question": question, "status": result["status"]})
        outcomes[group] = {"passed": passed, "total": len(dataset[group])}

    facts_passed = 0
    for case in dataset["facts"]:
        result = answer(case["question"])
        facts = result["facts"]
        ids = {fact["id"] for fact in facts}
        required = set(case["expected"])
        correct = (result["status"] == "grounded"
                   and (required <= ids if required else not ids)
                   and all(dataset["fact_values"].get(fact["id"]) == [fact["value"], fact["unit"]]
                           and fact["source"] == "data/demo_store.json" for fact in facts))
        facts_passed += bool(correct)
        if not correct:
            failures.append({"kind": "facts", "question": case["question"]})

    return {
        "dataset": dataset["version"], "scope": "synthetic_offline_regression",
        "live_llm_evaluated": False, "legacy_retrieval": evaluate_retrieval(),
        "graph_retrieval": {"cases": len(recalls), "hit_at_3": hits,
            "macro_recall_at_3": round(sum(recalls) / len(recalls), 4),
            "macro_precision_at_3": round(sum(precisions) / len(precisions), 4),
            "mrr_at_3": round(sum(reciprocal) / len(reciprocal), 4)},
        "citation_integrity": {"passed": valid_citations, "total": total_citations},
        "answer_grounding": {"passed": valid_grounded, "total": total_grounded},
        "facts": {"passed": facts_passed, "total": len(dataset["facts"])},
        **outcomes, "failures": failures,
    }


def passes_gate(report):
    # Regression floors, not production performance targets. Known retrieval
    # and abstention misses remain visible rather than silently removed.
    strict = ("citation_integrity", "answer_grounding", "facts", "blocked")
    return (all(report[k]["total"] > 0 and report[k]["passed"] == report[k]["total"] for k in strict)
            and report["graph_retrieval"]["macro_recall_at_3"] >= .75
            and report["abstention"]["passed"] >= 6
            and not any(f["kind"] == "abstention_leak" for f in report["failures"]))
