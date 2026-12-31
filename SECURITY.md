# Security & privacy

Basira is a portfolio demonstration, not a production commerce platform.

## Public demo

Docker builds default to `VITE_BASIRA_PUBLIC_DEMO_ONLY=1` and the container
defaults to `BASIRA_PUBLIC_DEMO_ONLY=1`. In that mode, the frontend does not
ask for credentials or offer uploads; the backend rejects all `/upload/`
requests before FastAPI parses a workbook. The optional Codex CLI is disabled.
The bundled sample store can still be analyzed and exported as a PDF.

Keep these settings enabled for internet-facing portfolio deployments.
This public portfolio snapshot uses the owner-approved bundled demonstration dataset and assets.
Do not add real merchant information, credentials or private development history.

## Local analysis

Private accounts now require actual server authentication, a restricted
database runtime role and scoped authorization. Do not enter real merchant
credentials or data into the portfolio demo. Uploads have size, archive,
sheet, row and column limits, and permission is verified before parsing.
Authenticated workbook analysis does not send the data to Codex.
The explicit loopback-only legacy workbook mode is for synthetic development
only.
The optional locally configured Codex CLI can receive a validated question
and structured analysis results; keep sensitive business information out
of those inputs unless the provider, access and retention policy have been
approved for that data.

Before using real merchant data, deploy and independently review the
authentication and authorization controls; add HTTPS, MFA, distributed
limits, resource controls, monitoring with redacted logs, and a documented
data handling/retention policy.

## Reporting

Report security concerns to the repository owner privately. Do not include
credentials, customer data or exploit details in a public issue.

### Basira 2.0 evidence lab

The new `/demo/intelligence/ask` uses the synthetic store only and accepts
a bounded question, never uploaded files. It uses a versioned internal
knowledge base and deterministic facts. The separate opt-in OpenAI evidence
ranking adapter is always disabled in public-demo mode. Only curated passages
and an allowlisted matched vocabulary are sent if enabled locally; no raw
question, store records or figures. The graph has no external action tools.
Its keyword-based injection filter is defense in depth, not a complete
security boundary. Real authentication, tenant isolation, rate limiting,
and security testing are still required for production. See
[the roadmap](docs/basira-2-roadmap.md) for configuration and limitations.

### Predictive demo boundary

`GET /demo/predictive/overview` uses only a reproducible, independent
synthetic history and preset inventory scenarios. It accepts no private
data, file, model URL, or credentials. Training is lazy and the response
is cached in-process. Risk estimates and anomaly alerts are advisory and
do not execute purchases or infer fraud. Real-world deployment requires
separate data quality, authorization, evaluation and resource controls.

### Semantic index and synthetic database

The public demo always uses in-memory hybrid retrieval; database access
requires explicit private opt-in, and the graph accepts only versioned
corpus passage identifiers, checksums and validated similarity scores.
The private database receives a query vector, which may contain information
about its input; use only a trusted database. No raw user question or
uploaded workbook is persisted by the web API. The migration/seed CLI
writes explicitly curated synthetic records only. Repository queries are
parameterized and store-scoped. Phase 4 adds authenticated tenant scope,
restricted database role and forced row-level security. Production identity
recovery, MFA and independent review are outstanding. See
[private security setup](docs/basira-2-security.md).

### Private account security (Phase 4)

The public demo blocks account/private routes and uploads. The private
workspace uses Argon2id password hashes, opaque expiring/revocable session
tokens stored as digests, server-assigned owner/analyst/viewer roles,
transaction-scoped forced RLS, and a separate non-owner runtime role.
Audit events omit raw credentials and business data. In-process rate limits
cover authentication and expensive routes; they are not distributed.
No uploaded workbook or actual conversation is persisted by default.
Read the full [security design and limitations](docs/basira-2-security.md)
before enabling a private deployment.
