"""Versioned PostgreSQL/pgvector persistence; deliberately internal and synthetic-only."""
import hashlib
import os
from pathlib import Path

import numpy as np
import psycopg
from pgvector.psycopg import register_vector
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from backend.app.intelligence.semantic import DIMENSION, MODEL_ID, index, passages

DEMO_STORE_ID = "basira-synthetic-demo-v1"
MIGRATIONS = Path(__file__).resolve().with_name("migrations")


def connect(dsn):
    # Database errors are handled by callers without showing credentials.
    return psycopg.connect(dsn, connect_timeout=3, options="-c statement_timeout=5000",
                           row_factory=dict_row)


def configure_vector(connection):
    """Resolve the installed extension schema, independently of the login role."""
    row = connection.execute("""SELECT n.nspname AS namespace
        FROM pg_catalog.pg_extension e
        JOIN pg_catalog.pg_namespace n ON n.oid=e.extnamespace
        WHERE e.extname='vector'""").fetchone()
    if not row:
        raise RuntimeError("Vector extension is not installed")
    # The migration admin may have installed vector into its eponymous schema
    # (e.g. basira) instead of public. Use the catalog-derived, quoted schema,
    # transaction-local, never a user-supplied search path.
    connection.execute("""SELECT pg_catalog.set_config('search_path',
        'pg_catalog, ' || pg_catalog.quote_ident(%s::text), true)""", (row["namespace"],))
    register_vector(connection)


def migrate(dsn):
    """Run versioned migrations atomically; reject changed applied SQL."""
    with connect(dsn) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(%s)", (42130987,))
            cursor.execute("CREATE SCHEMA IF NOT EXISTS basira")
            cursor.execute("""CREATE TABLE IF NOT EXISTS basira.schema_migrations (
                    version text PRIMARY KEY, checksum char(64) NOT NULL,
                    applied_at timestamptz NOT NULL DEFAULT now())""")
            for path in sorted(MIGRATIONS.glob("*.sql")):
                sql = path.read_text(encoding="utf-8")
                checksum = hashlib.sha256(sql.encode()).hexdigest()
                cursor.execute("SELECT checksum FROM basira.schema_migrations WHERE version = %s",
                               (path.name,))
                row = cursor.fetchone()
                if row:
                    if row["checksum"] != checksum:
                        raise RuntimeError("Applied migration checksum mismatch")
                    continue
                cursor.execute(sql, prepare=False)
                cursor.execute("INSERT INTO basira.schema_migrations(version, checksum) VALUES (%s, %s)",
                               (path.name, checksum))


class StoreRepository:
    """Every query is store-scoped. Not a substitute for authenticated tenancy."""

    def __init__(self, dsn: str, store_id: str):
        if not store_id or len(store_id) > 80:
            raise ValueError("A bounded store ID is required")
        self.dsn = dsn
        self.store_id = store_id

    def create_synthetic_store(self, name):
        with connect(self.dsn) as connection:
            connection.execute("""INSERT INTO basira.stores(store_id, name, synthetic)
                VALUES (%s, %s, true) ON CONFLICT (store_id) DO NOTHING""", (self.store_id, name))

    def seed_passages(self):
        """Index only the versioned, original synthetic retail guidance."""
        _, _, vectors = index()
        with connect(self.dsn) as connection:
            configure_vector(connection)
            with connection.cursor() as cursor:
                for doc, vector in zip(passages(), vectors):
                    cursor.execute("""INSERT INTO basira.knowledge_passages(
                        store_id, passage_id, model_id, title, body, source_uri, content_sha256, embedding)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                        ON CONFLICT (store_id, passage_id, model_id) DO UPDATE SET
                        title=EXCLUDED.title, body=EXCLUDED.body, source_uri=EXCLUDED.source_uri,
                        content_sha256=EXCLUDED.content_sha256, embedding=EXCLUDED.embedding,
                        updated_at=now()""",
                        (self.store_id, doc["id"], MODEL_ID, doc["title"], doc["text"],
                         doc["source_uri"], doc["sha256"], vector))

    def nearest(self, vector, connection_factory=connect):
        vector = np.asarray(vector, dtype=np.float32)
        if vector.shape != (DIMENSION,) or not np.isfinite(vector).all() or np.linalg.norm(vector) < 1e-8:
            raise ValueError("Invalid embedding")
        with connection_factory(self.dsn) as connection:
            configure_vector(connection)
            connection.execute("SELECT set_config('basira.store_id', %s, true)", (self.store_id,))
            rows = connection.execute("""SELECT passage_id AS id, content_sha256 AS sha256,
                1 - (embedding <=> %s) AS score
                FROM basira.knowledge_passages WHERE store_id=%s AND model_id=%s
                ORDER BY embedding <=> %s, passage_id LIMIT %s""",
                (vector, self.store_id, MODEL_ID, vector, len(passages()))).fetchall()
        return rows

    def save_snapshot(self, snapshot_id, payload):
        with connect(self.dsn) as connection:
            connection.execute("""INSERT INTO basira.store_snapshots(store_id, snapshot_id, payload)
                VALUES (%s,%s,%s) ON CONFLICT (store_id, snapshot_id)
                DO UPDATE SET payload=EXCLUDED.payload""", (self.store_id, snapshot_id, Jsonb(payload)))

    def get_snapshot(self, snapshot_id):
        with connect(self.dsn) as connection:
            return connection.execute("""SELECT snapshot_id,payload FROM basira.store_snapshots
                WHERE store_id=%s AND snapshot_id=%s""", (self.store_id, snapshot_id)).fetchone()

    def save_report(self, report_id, title, payload):
        with connect(self.dsn) as connection:
            connection.execute("""INSERT INTO basira.reports(store_id, report_id, title, payload)
                VALUES (%s,%s,%s,%s) ON CONFLICT (store_id, report_id)
                DO UPDATE SET title=EXCLUDED.title, payload=EXCLUDED.payload""",
                (self.store_id, report_id, title, Jsonb(payload)))

    def get_report(self, report_id):
        with connect(self.dsn) as connection:
            return connection.execute("""SELECT report_id,title,payload FROM basira.reports
                WHERE store_id=%s AND report_id=%s""", (self.store_id, report_id)).fetchone()

    def save_turn(self, conversation_id, turn_id, question, answer, citations):
        with connect(self.dsn) as connection:
            connection.execute("""INSERT INTO basira.conversation_turns(
                store_id, conversation_id, turn_id, question, answer, citations)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (store_id, conversation_id, turn_id) DO NOTHING""",
                (self.store_id, conversation_id, turn_id, question, answer, Jsonb(citations)))

    def get_conversation(self, conversation_id):
        with connect(self.dsn) as connection:
            return connection.execute("""SELECT turn_id,question,answer,citations
                FROM basira.conversation_turns WHERE store_id=%s AND conversation_id=%s
                ORDER BY created_at,turn_id""", (self.store_id, conversation_id)).fetchall()


def configured_dsn():
    return os.getenv("BASIRA_DATABASE_URL", "").strip()
