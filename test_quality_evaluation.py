import json

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.app.intelligence.quality import load_report, passes_gate, run_evaluation
from backend.app.intelligence.provider import rank_evidence
from backend.app.intelligence.semantic import hybrid_retrieve
from backend.app.main import create_app


def test_report_is_reproducible(monkeypatch):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "1")
    report = run_evaluation()
    assert passes_gate(report)
    assert report == load_report()
    assert report["live_llm_evaluated"] is False


def test_public_quality_endpoint(monkeypatch):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "1")
    r = TestClient(create_app()).get("/demo/intelligence/evaluation")
    assert r.status_code == 200
    assert r.json() == load_report()


@pytest.mark.parametrize("kind", ["valid", "unknown", "duplicate", "incomplete", "refusal",
                                  "malformed", "http-error", "timeout", "missing", "extra-field"])
def test_model_adapter_contract(kind, monkeypatch):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "0")
    monkeypatch.setenv("BASIRA_ENABLE_LLM", "1")
    monkeypatch.setenv("BASIRA_LLM_MODEL", "mock-model")
    monkeypatch.setenv("OPENAI_API_KEY", "synthetic-key")
    documents = hybrid_retrieve("المبيعات")
    assert len(documents) >= 2
    ids = [d["id"] for d in documents][::-1]

    def mock(request):
        body = json.loads(request.content)
        assert body["store"] is False
        assert set(body["text"]["format"]["schema"]["properties"]) == {"ordered_ids"}
        assert all(set(doc) == {"id", "title", "text", "matched_terms"} for doc in json.loads(body["input"]))
        if kind == "timeout":
            raise httpx.ReadTimeout("mock")
        if kind == "http-error":
            return httpx.Response(503)
        payload = {"status": "completed", "output": [{"type": "message", "content": [
            {"type": "output_text", "text": json.dumps({"ordered_ids": ids})}]}]}
        part = payload["output"][0]["content"][0]
        if kind == "unknown":
            part["text"] = json.dumps({"ordered_ids": ["invented", *ids[1:]]})
        if kind == "duplicate":
            part["text"] = json.dumps({"ordered_ids": [ids[0]] * len(ids)})
        if kind == "missing":
            part["text"] = json.dumps({"ordered_ids": ids[:-1]})
        if kind == "extra-field":
            part["text"] = json.dumps({"ordered_ids": ids, "answer": "unapproved claim"})
        if kind == "malformed":
            part["text"] = "not JSON"
        if kind == "incomplete":
            payload["status"] = "incomplete"
        if kind == "refusal":
            part.update(type="refusal", refusal="no")
        return httpx.Response(200, json=payload)

    result, mode = rank_evidence(documents, transport=httpx.MockTransport(mock))
    if kind == "valid":
        assert mode == "llm_ranked" and [doc["id"] for doc in result] == ids
    else:
        assert mode == "local_fallback" and result == documents

@pytest.mark.parametrize("tamper", ["answer", "citation"])
def test_supervisor_verifies_exact_evidence_and_answer(tamper):
    from backend.app.intelligence.workflow import verify
    docs = hybrid_retrieve("المبيعات")
    citations = [{k: doc[k] for k in ("id", "title", "text", "source", "source_uri", "sha256")}
                 for doc in docs]
    answer = " ".join(doc["text"] + f" [{doc['id']}]" for doc in citations)
    if tamper == "answer":
        answer += " Unapproved claim."
    else:
        citations[0]["text"] = "unapproved excerpt"
    result = verify({"status": "grounded", "citations": citations, "answer": answer, "trace": []})
    assert result["status"] == "no_evidence" and result["facts"] == result["citations"] == []
