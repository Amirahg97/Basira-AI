-- Provision with a migration administrator, separate from the web runtime.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'basira_runtime') THEN
        CREATE ROLE basira_runtime NOLOGIN NOSUPERUSER NOCREATEROLE NOCREATEDB NOREPLICATION NOBYPASSRLS;
    END IF;
END
$$;

CREATE TABLE basira.auth_users (
    user_id uuid PRIMARY KEY,
    store_id text NOT NULL REFERENCES basira.stores(store_id),
    email text NOT NULL UNIQUE CHECK (length(email) BETWEEN 3 AND 254),
    password_hash text NOT NULL,
    role text NOT NULL CHECK (role IN ('owner','analyst','viewer')),
    active boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE basira.auth_sessions (
    token_hash char(64) PRIMARY KEY,
    user_id uuid NOT NULL REFERENCES basira.auth_users(user_id) ON DELETE CASCADE,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX auth_sessions_user_id_idx ON basira.auth_sessions(user_id);
CREATE INDEX auth_sessions_expiry_idx ON basira.auth_sessions(expires_at);

CREATE TABLE basira.security_audit (
    event_id uuid PRIMARY KEY,
    store_id text REFERENCES basira.stores(store_id),
    user_id uuid REFERENCES basira.auth_users(user_id),
    action text NOT NULL CHECK (action IN ('login','logout','report_read','report_create','snapshot_list','conversation_read','upload','store_read','audit_read','authorization_denied')),
    outcome text NOT NULL CHECK (outcome IN ('success','denied','failure')),
    occurred_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX security_audit_scope_idx ON basira.security_audit(store_id, occurred_at DESC);

GRANT USAGE ON SCHEMA basira TO basira_runtime;
GRANT SELECT ON basira.auth_users TO basira_runtime;
GRANT SELECT, INSERT ON basira.auth_sessions TO basira_runtime;
GRANT UPDATE (revoked_at) ON basira.auth_sessions TO basira_runtime;
GRANT SELECT ON basira.stores, basira.knowledge_passages, basira.store_snapshots,
    basira.reports, basira.conversation_turns TO basira_runtime;
GRANT INSERT ON basira.reports TO basira_runtime;
GRANT SELECT, INSERT ON basira.security_audit TO basira_runtime;
-- No permission for the runtime to provision accounts, edit membership/roles,
-- change vectors or snapshots, update/delete audit records, or truncate tables.

ALTER TABLE basira.stores ENABLE ROW LEVEL SECURITY;
ALTER TABLE basira.stores FORCE ROW LEVEL SECURITY;
CREATE POLICY store_read ON basira.stores FOR SELECT TO basira_runtime
    USING (store_id = current_setting('basira.store_id', true));

ALTER TABLE basira.knowledge_passages ENABLE ROW LEVEL SECURITY;
ALTER TABLE basira.knowledge_passages FORCE ROW LEVEL SECURITY;
CREATE POLICY knowledge_read ON basira.knowledge_passages FOR SELECT TO basira_runtime
    USING (store_id = current_setting('basira.store_id', true));

ALTER TABLE basira.store_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE basira.store_snapshots FORCE ROW LEVEL SECURITY;
CREATE POLICY snapshots_read ON basira.store_snapshots FOR SELECT TO basira_runtime
    USING (store_id = current_setting('basira.store_id', true));

ALTER TABLE basira.reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE basira.reports FORCE ROW LEVEL SECURITY;
CREATE POLICY reports_read ON basira.reports FOR SELECT TO basira_runtime
    USING (store_id = current_setting('basira.store_id', true));
CREATE POLICY reports_insert ON basira.reports FOR INSERT TO basira_runtime
    WITH CHECK (store_id = current_setting('basira.store_id', true)
                AND current_setting('basira.user_role', true) IN ('owner','analyst'));

ALTER TABLE basira.conversation_turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE basira.conversation_turns FORCE ROW LEVEL SECURITY;
CREATE POLICY conversations_read ON basira.conversation_turns FOR SELECT TO basira_runtime
    USING (store_id = current_setting('basira.store_id', true));

ALTER TABLE basira.security_audit ENABLE ROW LEVEL SECURITY;
ALTER TABLE basira.security_audit FORCE ROW LEVEL SECURITY;
CREATE POLICY audit_read ON basira.security_audit FOR SELECT TO basira_runtime
    USING (store_id = current_setting('basira.store_id', true)
           AND current_setting('basira.user_role', true) = 'owner');
CREATE POLICY audit_insert ON basira.security_audit FOR INSERT TO basira_runtime
    WITH CHECK ((store_id IS NULL AND user_id IS NULL AND action = 'login' AND outcome = 'denied')
           OR (store_id = current_setting('basira.store_id', true)
               AND user_id::text = current_setting('basira.user_id', true)));
