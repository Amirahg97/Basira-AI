# Basira 2.0 — PostgreSQL and hybrid semantic retrieval

## What is implemented

- Versioned SQL migrations, transactional migration lock and checksum check.
- Synthetic store metadata, operational snapshots, aggregate reports and
  conversation turns stored as scoped PostgreSQL records. Only the explicit
  seed script writes curated synthetic examples; questions from the web UI,
  uploaded workbooks and real user data are **not automatically persisted**.
- pgvector `vector(8)` column, exact cosine-distance retrieval with a
  parameterized store and embedding-model filter, and source provenance (path,
  passage ID, content SHA-256, embedding-model fingerprint).
- Offline bilingual dense embeddings based on TF-IDF word and character
  features plus truncated SVD (latent semantic analysis, LSA), fitted only
  on the original eight passages and original bilingual domain anchors.
  This is a small domain-specific latent model, **not a pretrained neural
  transformer** or general-purpose cross-language model.
- A hybrid policy that retains lexical evidence, uses vector similarity for
  ordering and adds a strongly matching same-topic passage; if no lexical
  result exists, latent strength, cosine similarity and distinct-topic margin
  gate a semantic answer. These thresholds are heuristics, not calibrated
  probabilities or guarantees of correctness.
- Explicit pgvector opt-in in private local mode. The public demo uses the
  same offline hybrid model in memory and never connects to a database.
  In private mode, only the local query vector is sent to the configured
  database; raw questions are never stored or forwarded by this path. A
  vector can still carry information about its input, so use a trusted local
  database. Incomplete/stale/tampered indexes, errors, or timeouts fall back
  to the approved local corpus. Database contents cannot override the
  versioned passages or create arbitrary citations.
- Scope-specific repository APIs. This is application-level store scoping,
  Phase 3 alone did not provide authenticated tenant isolation. Phase 4 now
  applies restricted runtime roles and forced RLS; see the [security guide](basira-2-security.md).
  No public persistence endpoints are exposed; real data still requires a private production review.

## Architecture

```mermaid
flowchart LR
    Q[Arabic / English question] --> S[Bounded supervisor]
    S --> L[Lexical retrieval]
    S --> E[Local LSA encoder]
    E --> V[In-memory cosine]
    E -->|Private opt-in only| P[PostgreSQL + pgvector]
    P --> G[Verify model, corpus and scores]
    G -->|Missing, invalid or offline| V
    L --> H[Hybrid policy + abstention]
    V --> H
    G --> H
    H --> A[Deterministic facts + approved citations]
    A --> UI[Existing Arabic intelligence lab]
    M[Explicit migration and seed CLI] --> P
```

The vector corpus has eight entries; exact distance search is intentional.
An approximate HNSW index, larger multilingual neural embedding model and
large-corpus retrieval evaluation are future scaling measures, not part of
this small dataset experiment.

## Local setup (optional; no Render resources created)

1. Use the existing app without a database if desired. It still supports
   semantic retrieval.
2. For private testing, start the bundled Docker Compose configuration with
   an operator-chosen local password (not committed). The published database
   port binds to loopback only.

   ```bash
   export BASIRA_POSTGRES_PASSWORD='replace-with-your-local-password'
   docker compose -f compose.pgvector.yml up -d
   ```

3. Set `BASIRA_DATABASE_URL` in the local private environment to the connection
   URI matching your database (loopback port 5433, user and database
   `basira`). URL-encode special characters in the URI. Do not commit this value.
   The example password above is a placeholder, not a production secret.
4. With `BASIRA_PUBLIC_DEMO_ONLY=0`, run migrations and seed examples:

   ```bash
   python scripts/seed_semantic_store.py
   export BASIRA_ENABLE_VECTOR_DB=1
   python -m uvicorn backend.app.main:app --reload
   ```

5. Try the question **رفوف المحل فاضية**. The response includes
   `retrieval_mode: hybrid_pgvector` if the valid index is available, or
   `hybrid_local_fallback` if it is not. When running in the public demo it
   always uses `hybrid_local`. OpenAI evidence ranking is a separate optional
   setting and remains disabled by default.

Migrations expect a database role with extension/schema creation privileges.
Phase 4 now supplies a separate restricted runtime role, authenticated
users and forced row-level policies; see the [security guide](basira-2-security.md). The Compose
configuration is an optional development service only; no database is
created on Render and no paid service is required for the public demo.

## Evaluation

```bash
python scripts/evaluate_semantic.py
python -m pytest -q test_semantic.py
# A disposable, explicitly configured PostgreSQL + pgvector database:
python -m pytest -q test_postgres_integration.py
```

Set `BASIRA_TEST_DATABASE_URL` only for a disposable test database; the
integration tests apply the migrations and insert/remove synthetic test stores.
GitHub Actions includes a dedicated PostgreSQL 16 + pgvector 0.8.1 service
job. Local integration verification used PostgreSQL 18.6 with pgvector 0.8.6.

| Small domain-specific benchmark | Lexical | Hybrid |
|---|---:|---:|
| Correct passage in top 3 (Recall@3) | 4/20 (20%) | 19/20 (95%) |
| MRR@3 | 0.175 | 0.950 |
| Unsupported prompts correctly abstained | 8/8 | 8/8 |

The 20 Arabic/English examples were designed for the tiny domain corpus
and include paraphrases and intent-specific vocabulary; they are a regression
benchmark, **not an independent representative dataset or a measured
hallucination rate**. Some queries overlap with domain anchors. A remaining
miss is "كيف أقلل إعادة السلع للبائع بعد الشراء؟", where a lexical
inventory match overshadowed the returns intent. Lexical overlap can still
misroute questions; do not infer production reliability from this result.
A larger, independently labeled evaluation set and stronger neural embeddings
are appropriate next steps.

## Model lifecycle and persistence

The model fingerprint depends on the version, fixed corpus, aliases and
dimension; change the version when changing feature/model configuration.
Seed the new model's vector rows explicitly. Vector retrieval only accepts
the expected scoped model and passage digests and checks scores against the
offline trusted index before selecting source text. In this small experiment
the offline comparison is cheap but would need a different integrity
strategy at scale. No automatic persistence of user queries is enabled.
