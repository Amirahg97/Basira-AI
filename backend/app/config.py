import os


def public_demo_only() -> bool:
    """Restrict a public deployment to its bundled demonstration data."""
    return os.getenv("BASIRA_PUBLIC_DEMO_ONLY", "0").strip().lower() not in {
        "0", "false", "no", "off", "",
    }


def auth_database_url() -> str:
    """The restricted application login DSN; never the migration administrator."""
    return os.getenv("BASIRA_AUTH_DATABASE_URL", "").strip()


def local_workbooks_only() -> bool:
    """Explicit insecure developer compatibility, never with auth/public mode."""
    return (not public_demo_only() and not auth_database_url()
            and os.getenv("BASIRA_LOCAL_WORKBOOKS") == "1")
