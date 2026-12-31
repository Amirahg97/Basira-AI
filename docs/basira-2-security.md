# Basira 2.0 — private workspace security

Phase 4 replaces the simulated login with actual server-side authentication
for the **private synthetic workspace**. The existing internet-facing demo
continues to work without accounts and blocks every account, private and
uploaded-file route before parsing.

## Security boundary

| Control | Implemented |
|---|---|
| Passwords | Argon2id (19 MiB, 2 iterations, parallelism 1), unique salt, no plaintext password storage |
| Sessions | 256-bit opaque random bearer token, SHA-256 digest stored in PostgreSQL, 8-hour absolute lifetime, explicit revocation, active user and current role checked every request |
| Frontend | Credentials sent to server; bearer held in React memory, never local/session storage, cleared on logout and refresh; no fake sign-in |
| Roles | Owner and analyst may upload and create aggregate reports from scoped stored snapshots; viewer read-only; only owner can view scoped audit events |
| Tenant isolation | Store identity comes from authenticated session; parameterized queries and PostgreSQL FORCE ROW LEVEL SECURITY on stores, vectors, snapshots, reports, turns and audit |
| DB roles | Separate migration administrator and restricted `basira_runtime` group; app rejects privileged/member-of-privileged/owner runtime credentials |
| Rate limits | Bounded in-process fixed windows: account 5 login attempts/min, source client 10/min, global login 120/min; private, upload and demo request budgets; bounded Argon2 concurrency |
| Audit | Append-only application permissions, actor/store scope and outcome, timestamps; no password, bearer, email, uploaded file or raw prompt stored in events |
| AI | Additional normalization and injection checks, bounded deterministic workflow and approved sources; external Codex enhancement disabled for authenticated workbook analysis and demo analysis |
| HTTP | No-store on account/private/upload responses; nosniff, frame denial and no-referrer headers; sensitive JSON size bound; authorization before multipart parsing |

One account has one assigned store and server-managed role. Anonymous users
cannot create accounts or select a tenant. The private workspace can read
synthetic stored reports/conversations and create aggregate reports from
existing scoped synthetic snapshots. Workbook analysis is still transient;
uploaded files, real customer conversations and real merchant data are
not stored by the web API. Changing or disabling a user takes effect on
their next authenticated request.

## Setup: private local development only

Keep the live public Render demo configured as demo-only. Do not provision
a database or expose a real merchant account as part of the portfolio demo.

1. Start PostgreSQL + pgvector as documented in
   [semantic setup](basira-2-semantic.md). In a **separate administrator shell**
   set `BASIRA_PUBLIC_DEMO_ONLY=0` and `BASIRA_DATABASE_URL` to an administrator
   connection string with privileges to create the extension, schema and
   roles (local Compose database administrator is sufficient).
2. Run explicit migrations and synthetic seed:

   ```bash
   python scripts/seed_semantic_store.py
   ```

3. Provision the first private account and restricted database login.
   Use your own disposable local synthetic account. The script prompts for
   passwords without echoing or committing them. It refuses to reset an
   existing DB login or reuse an existing account.

   ```bash
   python scripts/provision_private_user.py --email owner@example.test --role owner --init-runtime
   ```

   Subsequent accounts omit `--init-runtime`, use distinct email addresses,
   and may select `--role analyst` or `--role viewer`. Select an existing
   synthetic store using `--store-id`; there is no self-registration.

4. Start the application from a different runtime shell. Set
   `BASIRA_AUTH_DATABASE_URL` to the restricted `basira_app` login URI, not
   the migration administrator URI. Set `BASIRA_PUBLIC_DEMO_ONLY=0`.
   Do not supply `BASIRA_DATABASE_URL` (administrator connection) to the
   authenticated web process. The optional pgvector retrieval path can use
   the restricted runtime DSN and fixed synthetic store context.

   ```bash
   python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
   cd frontend
   npm run dev
   ```

   For a production-mode private frontend build, use
   `VITE_BASIRA_PUBLIC_DEMO_ONLY=0`. Serve private deployments over HTTPS
   using an approved origin and correctly configured trusted reverse proxy.
   The local HTTP example is loopback only.

The old **explicit** loopback-only developer workbook mode remains available
with `BASIRA_LOCAL_WORKBOOKS=1` and `VITE_BASIRA_LOCAL_WORKBOOKS=1`, no auth
DSN, and public demo mode off. It is deliberately not authentication and
must never be enabled in an exposed deployment or used with real data.
By default private uploads require a valid session; absent DB configuration
does not silently enable anonymous access.

## API and controls

```mermaid
flowchart TD
    UI[Private login] --> L[Bounded login API]
    L --> H[Argon2id password verification]
    H --> S[Opaque session + stored digest]
    S --> A[Authenticated request]
    A --> R[Role authorization]
    R --> T[Transaction-local verified store and role]
    T --> DB[Restricted DB role + forced RLS]
    DB --> UI
    R --> LOG[Scoped append-only audit events]
    DEMO[Public demo] --> D[Synthetic analytics / hybrid retrieval]
    DEMO -. no access .-> A
```

- `POST /auth/login`, `GET /auth/me`, `POST /auth/logout`
- `GET /private/store`, `GET /private/snapshots`
- `GET /private/reports`, `GET /private/reports/{report_id}`
- `POST /private/reports`: accepts a scoped `snapshot_id` only, computes
  deterministic aggregate metrics; refuses a caller-supplied store ID.
- `GET /private/conversations/{conversation_id}`, `GET /private/audit`
  (audit is owner-only).
- `/upload/ask` and `/upload/insights` are checked before parsing the file.

RLS uses transaction-local context derived from the verified server identity.
Integration tests exercise SQL without application-supplied store WHERE
conditions and attempt unauthorized cross-store and viewer writes directly
under the non-owner role. The runtime role has no permission to create
accounts, change roles, change snapshots or vectors, or update/delete audit
events. The migration administrator remains privileged; RLS is not a defense
against a compromised trusted DB connection or arbitrary SQL execution.
Authorization is rechecked server-side; frontend controls are convenience,
not the security boundary.

## Reproduction and limitations

Run ordinary tests with `python -m pytest -q`. Real-DB tests run on an
explicit **disposable** database:

```bash
python -m pytest -q test_postgres_integration.py test_security_integration.py
```

Set `BASIRA_TEST_DATABASE_URL` to the test database only. The workflow
provisions a temporary restricted runtime login and synthetic stores/users,
verifies authentication, RLS, stored token digests, expiration/revocation,
role changes/denials, private API reads/writes, audits and scoped pgvector
retrieval, then cleans up test fixtures. The dedicated CI PostgreSQL service
runs these tests. Local verification used PostgreSQL 18.6 + pgvector 0.8.6.
Existing demo/financial tests remain enabled; legacy workbook tests now
explicitly use the loopback development flag.

This is not a production security certification. Still necessary before real
merchant data: HTTPS and secure secrets in a deployed environment, MFA,
account recovery, password rotation/rehashing policy, expired-session
cleanup/retention, centralized rate limits for multiple processes/instances
and appropriate proxy configuration, database backup/restore, network
policy, independent security/privacy review, resource protection at the
reverse proxy, monitoring and alerting. The bearer session is not persistent
in the browser; if a logout request cannot reach the server, it clears the
local token but server revocation is not guaranteed until expiry. The
audit table is protected from runtime update/delete, not tamper-proof
against database administrators, and not every denied request is stored
(e.g., rate-limit rejections are not persisted). The AI injection checks
are heuristic defense in depth, not complete prompt-injection prevention.
No real merchant accounts or external paid resources were created.
