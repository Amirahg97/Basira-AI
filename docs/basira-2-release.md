# Basira 2.0 — system architecture and release guide

## Architecture

The public demo and private synthetic workspace have distinct trust boundaries.

```mermaid
flowchart TD
    U[Arabic React dashboard] --> API[FastAPI: rate limits and request validation]
    API --> DEMO[Public demo routes]
    API --> AUTH[Private routes: revocable session and RBAC]
    DEMO --> D[24-order bundled retail example]
    DEMO --> RAG[LangGraph supervisor]
    RAG --> RET[Hybrid lexical and LSA retrieval]
    RET --> KB[Versioned retail knowledge passages]
    RET --> F[Deterministic facts and exact citation verification]
    D --> F
    F --> U
    DEMO --> P[Independent 280-day synthetic history]
    P --> TIME[Ridge / seasonal baseline and calibrated intervals]
    P --> A[Isolation Forest historical alerts]
    TIME --> B[Residual bootstrap stockout scenarios]
    TIME --> PLAN[Versioned deterministic decision policy]
    B --> PLAN
    A --> PLAN
    PLAN --> U
    AUTH --> RLS[Restricted PostgreSQL role and RLS]
    RLS --> STORE[Scoped reports, snapshots and audit]
    AUTH --> PDF[Private deterministic workbook analysis]
    PDF --> U
    API --> OPS[Bounded process-local redacted metrics]
    OPS --> OP[Operator-only token gate]
    KB -. Private opt-in .-> PG[pgvector]
    RET -. Private opt-in .-> LLM[OpenAI evidence-ID ranker]
    TEST[Offline evaluation cases and CI] --> RAG
    TEST --> PLAN
```

- The 24-order example and the separate 280-day/7-SKU synthetic training history
  are never combined to infer a real store's future performance.
- The public demo cannot access private account, file upload or report APIs.
  It requires no PostgreSQL or API key. The optional private LLM only ranks
  approved evidence IDs, not arbitrary generated financial claims.
- Decisions are deterministic summaries of predictions and historical alerts.
  The existing financial engine and PDF report workflow are preserved.

## Decision policy

`GET /demo/predictive/overview` now includes `action_plan`: policy version,
synthetic dataset ID, snapshot date and stable, evidence-linked recommendations.

- Inventory: high simulated risk (at least 70%) is high priority, medium
  risk (30% to under 70%) is medium priority, low risk gets no intervention.
  The proposed gap is the 90th-percentile simulated lead demand minus available
  stock floored at zero. Review confirmed stock, inbound orders, supplier lead
  time, and cost before any purchase.
- Anomaly: group historical test alerts by signal. Flag them for manual
  review, not assumed fraud or root cause; retain every evidence timestamp.
- Forecast: compare the forecast total with the prior equal-length
  synthetic period. Directional advice requires at least a 10% projected
  change, lower holdout WAPE than the seasonal baseline, and observed
  interval coverage at least the target. This is a transparent heuristic, not
  a validated business decision model. Weak model results prompt review.
- The UI supports priority and category filters, source links and local
  review checkmarks. A checkmark only acknowledges reading a recommendation.
  No procurement system, emails, external services or databases are updated
  by this public demo, and review state disappears after refresh.

## Local release validation

The implementation passed 192 backend tests (including actual PostgreSQL
and pgvector), with 92.09% statement coverage. The frontend passed 64 tests,
lint and a public production build. The synthetic decision queue includes
eight recommendations and three high-priority stock risks in the bundled
snapshot. The reproducible browser smoke test checks 1440px and 390px
layouts and the public isolation boundaries.

## Reproduce and verify

```sh
python -m pip install -r requirements-dev.txt
python scripts/evaluate_quality.py --check
python -m pytest -q --cov=backend/app --cov-fail-under=85
cd frontend
npm ci
npm test
npm run lint
VITE_BASIRA_PUBLIC_DEMO_ONLY=1 npm run build
```

Use a disposable PostgreSQL/pgvector instance and set
`BASIRA_TEST_DATABASE_URL` to run database integration tests.
CI runs the integration suite in a separate PostgreSQL service.

For full public browser verification, serve the built frontend with
`BASIRA_PUBLIC_DEMO_ONLY=1 python -m uvicorn backend.app.main:app --no-access-log`
from the repository root. Then from `frontend/` run:

```sh
BASIRA_CHROME_PATH=/path/to/chrome BASIRA_SMOKE_URL=http://127.0.0.1:8000 npm run test:public-smoke
```

The smoke test visits desktop and mobile layouts, loads predictions,
filters and acknowledges recommendations, opens evaluation, asks an
evidence-grounded question, verifies version and account/upload/operator
route denial, and checks for layout overflow and browser exceptions.

## Deployment and limitations

The public deployment uses the free existing Docker web service. See
`render.yaml` and `Dockerfile`; verify `GET /healthz` returns version 2.0.0,
exercise the browser smoke test and verify the specific deploy commit before
sharing the new version. No model credentials or paid resource are needed.

This is a portfolio prototype. Forecasts and performance estimates are
synthetic; real-world generalization, external LLM performance, independent
security assessment, production-grade monitoring, backups and recovery,
MFA, and distributed rate limiting are not established.
