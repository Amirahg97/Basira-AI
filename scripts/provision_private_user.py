"""Explicit administrator-only provisioning for a synthetic private workspace."""
import argparse
import getpass
import sys
from pathlib import Path
from uuid import uuid4

from psycopg import sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import public_demo_only
from backend.app.security.auth import ROLES, hash_password, normalize_email
from backend.app.storage.postgres import DEMO_STORE_ID, configured_dsn, connect, migrate


def password_prompt(label):
    value = getpass.getpass(label + ": ")
    if value != getpass.getpass("Confirm password: ") or not 12 <= len(value) <= 128:
        raise SystemExit("Passwords must match and contain 12–128 characters.")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--email",required=True)
    parser.add_argument("--store-id",default=DEMO_STORE_ID)
    parser.add_argument("--role",choices=sorted(ROLES),default="viewer")
    parser.add_argument("--init-runtime",action="store_true",help="Create a new basira_app database login once")
    args = parser.parse_args()
    dsn = configured_dsn()
    if public_demo_only() or not dsn:
        raise SystemExit("Use the administrator DSN only in an explicit private provisioning shell.")
    try:
        email = normalize_email(args.email)
    except ValueError:
        raise SystemExit("Use a valid account email.") from None
    encoded = hash_password(password_prompt("New account password"))
    db_password = password_prompt("New database runtime password") if args.init_runtime else None
    try:
        migrate(dsn)
        with connect(dsn) as conn:
            if not conn.execute("SELECT store_id FROM basira.stores WHERE store_id=%s AND synthetic",
                                (args.store_id,)).fetchone():
                raise ValueError("Unknown synthetic store")
            if args.init_runtime:
                if conn.execute("SELECT 1 FROM pg_roles WHERE rolname='basira_app'").fetchone():
                    raise ValueError("Runtime role already exists")
                conn.execute(sql.SQL("CREATE ROLE basira_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD {}").format(sql.Literal(db_password)))
                conn.execute("GRANT basira_runtime TO basira_app")
            conn.execute("""INSERT INTO basira.auth_users(user_id,store_id,email,password_hash,role)
                        VALUES (%s,%s,%s,%s,%s)""",(uuid4(),args.store_id,email,encoded,args.role))
    except Exception:
        raise SystemExit("Provisioning failed. Verify the synthetic store, unique account and administrator privileges.") from None
    print("Created a private synthetic-workspace account. Use the restricted database login in BASIRA_AUTH_DATABASE_URL; never the administrator DSN.")


if __name__ == "__main__":
    main()
