import os


def public_demo_only() -> bool:
    """Restrict a public deployment to its bundled demonstration data."""
    return os.getenv("BASIRA_PUBLIC_DEMO_ONLY", "0").strip().lower() not in {
        "0", "false", "no", "off", "",
    }
