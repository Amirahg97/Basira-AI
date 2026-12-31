"""Public offline hybrid retrieval and explicit, private-only pgvector opt-in."""
import math
import os

from backend.app.config import public_demo_only, auth_database_url
from backend.app.intelligence.semantic import embed_query, hybrid_retrieve, local_candidates
from backend.app.storage.postgres import DEMO_STORE_ID, StoreRepository, configured_dsn


def search(question):
    vector, strength = embed_query(question)
    local = local_candidates(vector)
    mode = "hybrid_local"
    candidates = local
    dsn = auth_database_url() or configured_dsn()
    if (not public_demo_only() and os.getenv("BASIRA_ENABLE_VECTOR_DB") == "1"
            and dsn and strength > 0):
        try:
            repository = StoreRepository(dsn, DEMO_STORE_ID)
            if auth_database_url():
                from backend.app.security.auth import runtime_connection
                remote = repository.nearest(vector, connection_factory=runtime_connection)
            else:
                remote = repository.nearest(vector)
            expected = {row["id"]: row for row in local}
            # Only approved versioned passages and valid vector distances. An
            # incomplete, stale or poisoned index cannot provide evidence.
            if (len(remote) != len(expected) or {row["id"] for row in remote} != set(expected)
                    or any(row["sha256"] != expected[row["id"]]["sha256"]
                           or not math.isfinite(row["score"])
                           or abs(row["score"] - expected[row["id"]]["score"]) > 1e-4
                           for row in remote)):
                raise ValueError("Vector index does not match the versioned corpus")
            candidates = remote
            mode = "hybrid_pgvector"
        except Exception:
            # Fail closed to the approved offline corpus, never show DB errors,
            # connection strings or untrusted database passages to users.
            mode = "hybrid_local_fallback"
    return hybrid_retrieve(question, candidates), mode
