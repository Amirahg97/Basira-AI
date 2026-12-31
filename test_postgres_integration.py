"""Real PostgreSQL/pgvector tests. Set BASIRA_TEST_DATABASE_URL for disposable DB."""
import os
import uuid

import numpy as np
import pytest

from backend.app.intelligence.retrieval import search
from backend.app.intelligence.semantic import MODEL_ID, embed_query, local_candidates, passages
from backend.app.storage.postgres import DEMO_STORE_ID, StoreRepository, connect, migrate

DSN = os.getenv("BASIRA_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not DSN, reason="requires a disposable PostgreSQL + pgvector test database")


@pytest.fixture(scope="module")
def repositories():
    migrate(DSN)
    migrate(DSN)  # Idempotent deployment migration.
    a, b = (StoreRepository(DSN, f"test-{uuid.uuid4().hex}") for _ in range(2))
    for repo in (a, b):
        repo.create_synthetic_store("Synthetic test store")
    a.seed_passages()
    yield a, b
    # Clean up only the test-created synthetic tenant rows.
    with connect(DSN) as connection:
        connection.execute("DELETE FROM basira.stores WHERE store_id IN (%s,%s)", (a.store_id, b.store_id))


def test_migrations_and_extension_exist(repositories):
    with connect(DSN) as connection:
        assert connection.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()
        versions = connection.execute("SELECT version FROM basira.schema_migrations ORDER BY version").fetchall()
        assert [v["version"] for v in versions] == ["001_initial.sql", "002_snapshots.sql", "003_security.sql"]


def test_actual_pgvector_order_scores_and_scoping(repositories):
    first, second = repositories
    vector, _ = embed_query("رفوف المحل فاضية")
    actual = first.nearest(vector)
    expected = local_candidates(vector)
    assert len(actual) == len(passages())
    assert actual[0]["id"] == "inventory-action"
    assert [r["id"] for r in actual] == [r["id"] for r in expected]
    assert np.allclose([r["score"] for r in actual], [r["score"] for r in expected], atol=1e-5)
    assert second.nearest(vector) == []


def test_reports_snapshots_conversations_are_store_scoped(repositories):
    first, second = repositories
    first.save_snapshot("same-id", {"orders": [{"id": 1, "total": 15}]})
    first.save_report("same-id", "report A", {"value": 15})
    first.save_turn("same-id", "turn-1", "sample question", "sample answer", ["inventory-action"])
    assert second.get_snapshot("same-id") is None
    assert second.get_report("same-id") is None
    assert second.get_conversation("same-id") == []
    second.save_snapshot("same-id", {"orders": [{"id": 2, "total": 30}]})
    second.save_report("same-id", "report B", {"value": 30})
    second.save_turn("same-id", "turn-1", "different sample", "different answer", [])
    assert first.get_snapshot("same-id")["payload"]["orders"][0]["total"] == 15
    assert second.get_snapshot("same-id")["payload"]["orders"][0]["total"] == 30
    assert first.get_report("same-id")["payload"]["value"] == 15
    assert second.get_report("same-id")["payload"]["value"] == 30
    assert first.get_conversation("same-id")[0]["answer"] == "sample answer"
    assert second.get_conversation("same-id")[0]["answer"] == "different answer"
    assert first.get_report("same-id' OR '1'='1") is None


def test_graph_uses_actual_pgvector_then_detects_stale_index(repositories, monkeypatch):
    a, _ = repositories
    monkeypatch.setattr("backend.app.intelligence.retrieval.DEMO_STORE_ID", a.store_id)
    monkeypatch.setenv("BASIRA_PUBLIC_DEMO_ONLY", "0")
    monkeypatch.setenv("BASIRA_ENABLE_VECTOR_DB", "1")
    monkeypatch.setenv("BASIRA_DATABASE_URL", DSN)
    docs, mode = search("رفوف المحل فاضية")
    assert mode == "hybrid_pgvector" and docs[0]["id"] == "inventory-action"
    with connect(DSN) as connection:
        connection.execute("""UPDATE basira.knowledge_passages SET content_sha256=%s
             WHERE store_id=%s AND passage_id=%s AND model_id=%s""",
             ("0"*64, a.store_id, "inventory-action", MODEL_ID))
    try:
        docs, mode = search("رفوف المحل فاضية")
        assert mode == "hybrid_local_fallback" and docs[0]["id"] == "inventory-action"
    finally:
        a.seed_passages()
