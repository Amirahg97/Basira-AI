"""Offline semantic search, guardrails, provenance and evaluation regression."""
import numpy as np
import pytest
from fastapi.testclient import TestClient

from backend.app.intelligence.evaluation import evaluate
from backend.app.intelligence.knowledge import retrieve
from backend.app.intelligence.retrieval import search
from backend.app.intelligence.semantic import DIMENSION, MODEL_ID, embed_query, hybrid_retrieve, index, local_candidates
from backend.app.intelligence.workflow import answer_demo
from backend.app.main import app


def test_dense_vectors_are_reproducible_and_unit_normalized():
    _, _, vectors = index()
    assert vectors.shape == (8, DIMENSION)
    assert MODEL_ID.startswith("retail-lsa-v1-")
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1)
    first, strength = embed_query("رفوف المحل فاضية")
    second, second_strength = embed_query("رفوف المحل فاضية")
    assert np.allclose(first, second) and strength == second_strength
    assert np.isclose(np.linalg.norm(first), 1)


@pytest.mark.parametrize(("question", "expected"), [
    ("رفوف المحل فاضية", "inventory-action"),
    ("الطرود طولت وما وصلت", "orders-delay"),
    ("How do I increase basket size?", "sales-action"),
    ("What if shoppers send items back?", "returns-action"),
    ("كيف أحافظ على سرية معلومات الأشخاص؟", "privacy-guidance"),
])
def test_semantic_paraphrases_with_no_lexical_match(question, expected):
    assert not retrieve(question)
    result = TestClient(app).post("/demo/intelligence/ask", json={"question": question}).json()
    assert result["status"] == "grounded"
    assert result["retrieval_mode"] == "hybrid_local"
    assert result["citations"][0]["id"] == expected
    assert result["citations"][0]["match"] == "semantic"
    assert result["citations"][0]["source_uri"] == "backend/app/intelligence/knowledge.py"
    assert len(result["citations"][0]["sha256"]) == 64
    assert 0 <= result["citations"][0]["retrieval_score"] <= 1


def test_small_retrieval_benchmark_reports_misses_as_well_as_hits():
    result = evaluate()
    assert result["hybrid"]["hit_at_3"] > result["lexical"]["hit_at_3"]
    assert result["hybrid"]["total"] == 20
    assert result["hybrid"]["abstentions"] == result["hybrid"]["unknown_total"]
    assert len(result["hybrid"]["misses"]) == result["hybrid"]["total"]-result["hybrid"]["hit_at_3"]


def test_semantic_only_provider_context_uses_fixed_topics_not_raw_query():
    matches = hybrid_retrieve("رفوف المحل فاضية user@example.com")
    assert matches[0]["matched_terms"] == ["inventory"]
    assert "user@example.com" not in str(matches)


def test_public_demo_never_connects_database(monkeypatch):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "1")
    monkeypatch.setenv("BASIRA_ENABLE_VECTOR_DB", "1")
    monkeypatch.setenv("BASIRA_DATABASE_URL", "postgresql://unused")
    def fail(*_):
        pytest.fail("Public demo tried to connect")
    monkeypatch.setattr("backend.app.intelligence.retrieval.StoreRepository", fail)
    documents, mode = search("رفوف المحل فاضية")
    assert documents[0]["id"] == "inventory-action" and mode == "hybrid_local"


def test_database_failure_and_poisoned_index_fall_back(monkeypatch):
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "0")
    monkeypatch.setenv("BASIRA_ENABLE_VECTOR_DB", "1")
    monkeypatch.setenv("BASIRA_DATABASE_URL", "postgresql://unused")
    class Failing:
        def __init__(self, *_):
            pass
        def nearest(self, _):
            raise ConnectionError("not available")
    monkeypatch.setattr("backend.app.intelligence.retrieval.StoreRepository", Failing)
    assert search("رفوف المحل فاضية")[1] == "hybrid_local_fallback"
    class Poisoned(Failing):
        def nearest(self, vector):
            results = local_candidates(vector)
            results[0]["sha256"] = "invented"
            return results
    monkeypatch.setattr("backend.app.intelligence.retrieval.StoreRepository", Poisoned)
    result = answer_demo("رفوف المحل فاضية")
    assert result["retrieval_mode"] == "hybrid_local_fallback"
    assert result["citations"][0]["id"] == "inventory-action"
    assert result["citations"][0]["sha256"] != "invented"
