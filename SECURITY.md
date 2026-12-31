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

The local login screen is a prototype, not authentication. Never enter
real credentials. Uploads have size, archive, sheet, row and column limits,
but local mode is not designed for untrusted public traffic.
The optional locally configured Codex CLI can receive a validated question
and structured analysis results; keep sensitive business information out
of those inputs unless the provider, access and retention policy have been
approved for that data.

For real merchant data, add proper authentication and authorization,
resource limits and rate limiting, monitoring with redacted logs,
and a documented data handling/retention policy before deployment.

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
parameterized and store-scoped; they are not authorization or row-level
security. Production user accounts, RLS, restricted roles and access
controls are outstanding. See [semantic setup](docs/basira-2-semantic.md).
