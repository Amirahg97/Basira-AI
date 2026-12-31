# Basira 2.0 — architecture and delivery roadmap

## Phase 1: evidence-grounded intelligence (implemented)

The existing dashboard, uploaded-file workflow, PDF reports and deterministic
analytics continue to work. This phase adds a separately scoped endpoint
`POST /demo/intelligence/ask`, using only the bundled synthetic store.

```mermaid
flowchart TD
    UI[Arabic demo lab] --> API[FastAPI validation]
    API --> S[Supervisor: bounded scope]
    S -->|Allowed| R[Hybrid retrieval: curated passages]
    S -->|Blocked| C[Deterministic composer]
    R -->|No evidence| C
    R -->|Evidence found| A[Analytics: existing financial engine]
    A --> L[Evidence ranking]
    L -->|Default and public demo| C
    L -->|Explicit local opt-in| O[OpenAI Responses API]
    O -->|Validated IDs or local fallback| C
    C --> V[Evidence verification]
    V --> UI
```

Each graph role has a restricted responsibility, not autonomous access to
tools. The supervisor uses an explicit routing policy. Only the approved
knowledge snippets, IDs and matched vocabulary reach the optional model.
The model can reorder the cited passages; it cannot change their contents,
compute financial figures, request tools, or produce arbitrary answer text.
No raw user question, order row, customer record or financial aggregate is
sent to that adapter. Graph tracing is disabled for this workflow.

Phase 1 originally used normalization and token overlap; Phase 3 adds local
latent-semantic embeddings and private opt-in pgvector. The knowledge base
remains intentionally small and auditable. Unsupported questions should
abstain, but lexical overlap, similarity heuristics and injection patterns are imperfect;
this is not a comprehensive prompt-injection or production security system.

### Local configuration (optional)

The default works offline with no credentials. To opt in to real model
ranking in a private local environment, configure all three variables:

- `BASIRA_ENABLE_LLM=1`
- `BASIRA_LLM_MODEL`: a Responses API model supporting structured outputs
- `OPENAI_API_KEY`: your own key set securely in your environment, never Git

`BASIRA_PUBLIC_DEMO_ONLY=1` overrides this opt-in and prevents the model call.
The endpoint sends `store: false` and validates structured evidence IDs.
An error, invalid ID set, refusal or timeout falls back to local ranking.
A model call could incur API costs; no service is provisioned automatically.
The adapter has mock-transport tests; no real API key or live paid call was
used during development.

### Evaluation

Run `python -m pytest -q` and `cd frontend && npm test`.
Eight curated Arabic/English retrieval cases test expected citation hits;
additional tests verify abstention, invoice-independent aggregate integrity,
provider privacy, public-demo isolation, and validated fallback. This is a
small regression suite, not a representative hallucination benchmark.
The returned processing time is per request (not an operational SLA).

## Phase 2: predictive analytics (implemented)

The new [predictive analytics module](basira-2-predictive.md) trains a
calendar-feature Ridge demand forecast and compares it against a seasonal
naive baseline with chronological validation, separate interval calibration
and a held-out test. SKU demand is used for bootstrapped stockout scenarios;
an Isolation Forest identifies unusual sales and return patterns. An Arabic
dashboard shows model evaluation, demand, risks and alerts. All training and
evaluation use a separate seeded synthetic history, never real uploaded data.

## Phase 3: PostgreSQL and semantic retrieval (implemented for synthetic data)

The new [semantic retrieval and persistence module](basira-2-semantic.md)
adds offline bilingual LSA embeddings, hybrid lexical/semantic retrieval,
versioned PostgreSQL migrations, store-scoped synthetic snapshots, reports
and conversation turns, and optional private pgvector cosine search.
The public demo requires no database and does not store user queries.
Local actual PostgreSQL and pgvector integration tests passed; the dedicated
CI job tests the PostgreSQL 16 service. This phase does not introduce
production authentication or deploy paid infrastructure.

## Phase 4: private authentication and tenant security (implemented for synthetic workspace)

The [security module](basira-2-security.md) adds password hashing,
revocable private sessions, server-derived owner/analyst/viewer roles,
restricted database runtime credentials, forced RLS, scoped private reports,
audit events and bounded rate limiting. Prompt-injection checks remain
heuristic and private workbook analysis is deterministic without external LLM
enhancement. The public demo is unchanged. Independent security review,
MFA, distributed rate limits and production recovery/operations are not yet implemented.

## Phase 5: quality evaluation and operations (implemented)

The [quality and operations guide](basira-2-quality.md) documents a
versioned graph evaluation with explicit failure cases, mock LLM contract
tests, a CI coverage gate, and protected process-local latency/error
telemetry. No live paid model or real customer dataset is evaluated.

## Phase 6: integrated executive decision experience (implemented)

The [system architecture and release guide](basira-2-release.md) describes
the versioned decision policy, evidence-linked planning queue, priority and
category filters, local review state, synthetic boundaries and reproducible
desktop/mobile release checks. No new financial calculation or procurement
side effect is introduced.

The original demo contains 24 dated order records and aggregate stock/sold
counts. It has no dated per-product sales, suppliers' lead times, costs,
or verified labels for anomalies. Phase 1 does not infer future demand,
net profit, stockout dates or fraud from that limited dataset.
