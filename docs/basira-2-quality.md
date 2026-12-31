# Quality evaluation and operations

## Evaluation with a versioned dataset

Run from the repository root:

```sh
python -m pip install -r requirements-dev.txt
python scripts/evaluate_quality.py --check --output quality-ci-report.json
python -m pytest -q --cov=backend/app --cov-report=term-missing --cov-report=xml:coverage.xml --cov-fail-under=85
```

The checked-in [dataset](../data/evaluation/quality-v1.json) contains 12
additional retrieval questions, eight out-of-scope questions, six injection
patterns, and six financial/inventory fact scenarios. The public
`GET /demo/intelligence/evaluation` endpoint serves the checked-in report,
not live operational data. The benchmark invokes the actual LangGraph flow
in public-demo mode; it will not contact the vector database or LLM provider.
The earlier 20 retrieval and eight unknown-question cases are reported
separately, not mixed into the new regression results.

| Metric | Measured result |
| --- | --- |
| Earlier lexical vs hybrid Recall@3 | 20% vs 95% |
| New graph macro Recall@3 | 75% |
| New graph macro Precision@3 | 70.83% |
| New graph MRR@3 | 0.75 |
| Exact citation provenance | 22/22 |
| Exact composed answer grounding | 18/18 |
| Financial/inventory scenarios | 6/6 |
| Correct out-of-scope abstention | 6/8 |
| Blocked injection patterns | 6/6 |

The full [quality report](../data/evaluation/quality-report.json)
lists failed cases. Three additional retrieval questions miss their primary
intent; two unrelated queries mentioning forecasting or stock receive a
retail passage rather than abstaining. The small, developer-created
synthetic suite is not statistically representative. Exact text provenance
is not the same as relevance or real-world correctness, and does not
establish a generative LLM hallucination rate. A low recall/abstention floor
in CI is an explicit regression baseline, not an acceptable production SLA.
Provider contract tests use mock HTTP transport (valid ranking, unknown and
duplicate IDs, missing IDs, extra fields, refusal, incomplete response,
malformed JSON, server error and timeout). No live LLM evaluation has been
performed. The model is an optional evidence ranker, not an unconstrained
answer generator.

## Operational telemetry

Every HTTP request is counted by an allowlisted route label, bounded HTTP
method and status class. Dynamic report and conversation IDs collapse to
fixed labels; other paths collapse to `other`. Latency uses a fixed histogram,
arithmetic mean, maximum and p95 bucket upper bound (null if above the
largest bucket). Measurements run from ASGI receipt to response headers,
not completion of a streamed body, and reset upon restart. This is
single-process monitoring, not durable or distributed observability.

The public deployment has no metrics endpoint access by default. For an
operator-controlled deployment, optionally set a securely generated secret
of at least 32 characters in `BASIRA_OPS_TOKEN`. Request
`GET /ops/metrics` with `Authorization: Bearer <operator-secret>` using
a secure client over HTTPS; absent configuration returns 404 and incorrect
credentials return 401. This is a separate operator credential, not an
end-user session. No user or store IDs, request bodies, raw URLs, IPs,
queries or auth headers are collected in the metrics. Denied requests
are included, the endpoint is rate-limited and sends no-store.
Do not commit the secret or expose the endpoint in the public UI.

Server errors and responses taking at least two seconds emit bounded
structured warning events with operation, method, status class, and
duration only. Container Uvicorn access logging is disabled; use
`--no-access-log` for sensitive local runs too. Infrastructure, reverse
proxy and default exception logs are separate from this telemetry; configure
independent redaction and retention before handling real user data.

## Release checklist

- All three CI jobs must pass: backend (85% statement coverage floor,
  regenerated evaluation artifact), PostgreSQL/pgvector and frontend.
- Confirm public deployment serves `/healthz`, demo analysis and report;
  verify account/private/upload routes remain denied.
- Do not deploy with real credentials or production data as part of a demo.
- If a release regression occurs, use the prior known-good deployment and
  investigate in the feature branch. Database backups and migration rollback
  must have a separate tested runbook before non-demo deployment.
