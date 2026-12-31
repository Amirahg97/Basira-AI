"""Opaque, revocable sessions; credentials and authorization are server-side."""
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import re
import secrets
from uuid import UUID, uuid4
from threading import BoundedSemaphore

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from psycopg.types.json import Jsonb

from backend.app.config import auth_database_url
from backend.app.storage.postgres import connect

# OWASP minimum Argon2id parameters; explicit bounded password input.
HASHER = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, hash_len=32, salt_len=16)
SESSION_HOURS = 8
_PASSWORD_SLOTS = BoundedSemaphore(4)
ROLES = frozenset(("owner", "analyst", "viewer"))
TOKEN_PATTERN = re.compile(r"^[A-Za-z0-9_-]{43}$")


class AuthUnavailable(RuntimeError):
    pass


class InvalidCredentials(ValueError):
    pass


@dataclass(frozen=True)
class Principal:
    user_id: UUID
    store_id: str
    email: str
    role: str

    @property
    def can_write(self):
        return self.role in ("owner", "analyst")

    def public(self):
        return {"user_id": str(self.user_id), "store_id": self.store_id,
                "email": self.email, "role": self.role}


def normalize_email(value):
    email = value.strip().casefold()
    if len(email) > 254 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Invalid email")
    return email


def hash_password(password):
    if not 12 <= len(password) <= 128:
        raise ValueError("Password length must be 12–128 characters")
    return HASHER.hash(password)


@lru_cache(maxsize=1)
def dummy_hash():
    return HASHER.hash(secrets.token_urlsafe(32))


def verify_password(encoded, password):
    try:
        return HASHER.verify(encoded, password)
    except (VerificationError, InvalidHashError):
        return False


def token_digest(token):
    if not isinstance(token, str) or not TOKEN_PATTERN.fullmatch(token):
        raise InvalidCredentials("Invalid session")
    return hashlib.sha256(token.encode("ascii")).hexdigest()


def runtime_connection(dsn=None):
    """Reject privileged runtime credentials, including privileged memberships."""
    dsn = dsn or auth_database_url()
    if not dsn:
        raise AuthUnavailable("Private authentication is not configured")
    conn = connect(dsn)
    try:
        valid = conn.execute("""SELECT
           pg_has_role(current_user, 'basira_runtime', 'USAGE') AS runtime_member,
           EXISTS (SELECT 1 FROM pg_roles r
             WHERE pg_has_role(current_user, r.oid, 'MEMBER')
             AND (r.rolsuper OR r.rolbypassrls OR r.rolcreaterole OR r.rolcreatedb OR r.rolreplication
                  OR r.rolname IN ('pg_read_all_data','pg_write_all_data'))) AS privileged,
           EXISTS (SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
             WHERE n.nspname='basira' AND c.relkind IN ('r','p')
             AND pg_has_role(current_user,c.relowner,'MEMBER')) AS owns_table""").fetchone()
        if not valid["runtime_member"] or valid["privileged"] or valid["owns_table"]:
            raise AuthUnavailable("A restricted runtime database role is required")
        return conn
    except Exception:
        conn.close()
        raise


def scope(conn, principal):
    # Transaction-local values; never from request JSON, headers or user-supplied store IDs.
    conn.execute("""SELECT set_config('basira.store_id', %s, true),
                 set_config('basira.user_role', %s, true),
                 set_config('basira.user_id', %s, true)""",
                 (principal.store_id, principal.role, str(principal.user_id)))


def _principal(row):
    return Principal(row["user_id"], row["store_id"], row["email"], row["role"])


def audit(conn, principal, action, outcome):
    if principal:
        scope(conn, principal)
    conn.execute("""INSERT INTO basira.security_audit(event_id,store_id,user_id,action,outcome)
                 VALUES (%s,%s,%s,%s,%s)""",
                 (uuid4(), principal.store_id if principal else None,
                  principal.user_id if principal else None, action, outcome))


def record(principal, action, outcome):
    with runtime_connection() as conn:
        audit(conn, principal, action, outcome)


def login(email, password):
    try:
        email = normalize_email(email)
    except ValueError:
        # The endpoint returns the same message for unknown and invalid identities.
        email = ""
    with runtime_connection() as conn:
        row = conn.execute("""SELECT user_id, store_id, email, role, active, password_hash
                           FROM basira.auth_users WHERE email=%s""", (email,)).fetchone()
        if not _PASSWORD_SLOTS.acquire(timeout=2):
            raise AuthUnavailable("Too many concurrent password checks")
        try:
            valid = verify_password(row["password_hash"] if row else dummy_hash(), password)
        finally:
            _PASSWORD_SLOTS.release()
        if not row or not row["active"] or not valid:
            audit(conn, None, "login", "denied")
            conn.commit()
            raise InvalidCredentials("Invalid credentials")
        principal = _principal(row)
        token = secrets.token_urlsafe(32)
        expiry = datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS)
        conn.execute("""INSERT INTO basira.auth_sessions(token_hash,user_id,expires_at)
                       VALUES (%s,%s,%s)""", (token_digest(token), principal.user_id, expiry))
        audit(conn, principal, "login", "success")
        return token, expiry, principal


def authenticate(token):
    digest = token_digest(token)
    with runtime_connection() as conn:
        row = conn.execute("""SELECT u.user_id,u.store_id,u.email,u.role
            FROM basira.auth_sessions s JOIN basira.auth_users u ON u.user_id=s.user_id
            WHERE s.token_hash=%s AND s.revoked_at IS NULL AND s.expires_at>now() AND u.active""",
            (digest,)).fetchone()
        if not row:
            raise InvalidCredentials("Invalid session")
        return _principal(row)


def logout(token, principal):
    with runtime_connection() as conn:
        conn.execute("""UPDATE basira.auth_sessions SET revoked_at=now()
                      WHERE token_hash=%s AND user_id=%s AND revoked_at IS NULL""",
                     (token_digest(token), principal.user_id))
        audit(conn, principal, "logout", "success")


class PrivateRepository:
    """Expose only server-authenticated store scope, with RLS independently enforced."""
    def __init__(self, principal):
        self.principal = principal

    def store(self):
        with runtime_connection() as conn:
            scope(conn, self.principal)
            row = conn.execute("SELECT store_id,name,synthetic FROM basira.stores WHERE store_id=%s",
                               (self.principal.store_id,)).fetchone()
            audit(conn, self.principal, "store_read", "success" if row else "denied")
            return row

    def reports(self, report_id=None):
        with runtime_connection() as conn:
            scope(conn, self.principal)
            if report_id is None:
                result = conn.execute("""SELECT report_id,title,created_at FROM basira.reports
                   WHERE store_id=%s ORDER BY created_at DESC,report_id LIMIT 100""",
                   (self.principal.store_id,)).fetchall()
            else:
                result = conn.execute("""SELECT report_id,title,payload,created_at FROM basira.reports
                   WHERE store_id=%s AND report_id=%s""", (self.principal.store_id,report_id)).fetchone()
            audit(conn, self.principal, "report_read", "success" if result is not None else "denied")
            return result

    def snapshots(self):
        with runtime_connection() as conn:
            scope(conn, self.principal)
            result = conn.execute("""SELECT snapshot_id,created_at FROM basira.store_snapshots
                       WHERE store_id=%s ORDER BY created_at DESC LIMIT 100""",
                       (self.principal.store_id,)).fetchall()
            audit(conn, self.principal, "snapshot_list", "success")
            return result

    def generate_report(self, snapshot_id):
        from backend.app.services.business_insights import BusinessInsightsEngine
        with runtime_connection() as conn:
            scope(conn, self.principal)
            if not self.principal.can_write:
                audit(conn, self.principal, "authorization_denied", "denied")
                conn.commit()
                raise PermissionError("Read-only role")
            source = conn.execute("""SELECT payload FROM basira.store_snapshots
                    WHERE store_id=%s AND snapshot_id=%s""", (self.principal.store_id,snapshot_id)).fetchone()
            if not source:
                audit(conn, self.principal, "report_create", "denied")
                return None
            payload = source["payload"]
            metrics = BusinessInsightsEngine().analyze(payload.get("orders", []))["metrics"]
            safe = {key: metrics[key] for key in ("total_orders", "total_sales", "delayed_orders")}
            report_id = str(uuid4())
            title = "تقرير مؤشرات المتجر"
            conn.execute("""INSERT INTO basira.reports(store_id,report_id,title,payload) VALUES (%s,%s,%s,%s)""",
                         (self.principal.store_id,report_id,title,Jsonb(safe)))
            audit(conn, self.principal, "report_create", "success")
            return {"report_id":report_id,"title":title,"payload":safe}

    def conversation(self, conversation_id):
        with runtime_connection() as conn:
            scope(conn, self.principal)
            rows = conn.execute("""SELECT turn_id,question,answer,citations FROM basira.conversation_turns
                   WHERE store_id=%s AND conversation_id=%s ORDER BY created_at,turn_id LIMIT 100""",
                   (self.principal.store_id,conversation_id)).fetchall()
            audit(conn, self.principal,"conversation_read","success" if rows else "denied")
            return rows

    def audit_events(self):
        if self.principal.role != "owner":
            raise PermissionError("Owner only")
        with runtime_connection() as conn:
            scope(conn, self.principal)
            rows = conn.execute("""SELECT action,outcome,occurred_at,user_id
                   FROM basira.security_audit WHERE store_id=%s ORDER BY occurred_at DESC LIMIT 100""",
                   (self.principal.store_id,)).fetchall()
            audit(conn, self.principal, "audit_read", "success")
            return rows
