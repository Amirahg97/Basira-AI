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
