"""Explicit local schema and synthetic-store initialization; no uploaded data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import public_demo_only
from backend.app.storage.postgres import DEMO_STORE_ID, StoreRepository, configured_dsn, migrate
from backend.app.services.business_insights import BusinessInsightsEngine
from backend.app.services.data_service import DataService


def main():
    if public_demo_only():
        raise SystemExit("Do not initialize a database in public-demo mode.")
    dsn = configured_dsn()
    if not dsn:
        raise SystemExit("Set BASIRA_DATABASE_URL in the private local environment.")
    try:
        migrate(dsn)
        repository = StoreRepository(dsn, DEMO_STORE_ID)
        repository.create_synthetic_store("Basira synthetic demo")
        repository.seed_passages()
        data = DataService.load_demo_store()
        # Persist only synthetic operations with explicitly allowlisted fields.
        repository.save_snapshot("sample-snapshot", {
            "orders": [{k: order[k] for k in ("id", "total", "status", "date")} for order in data["orders"]],
            "products": [{k: product[k] for k in ("id", "name", "stock", "sold")} for product in data["products"]],
        })
        metrics = BusinessInsightsEngine().analyze(data["orders"])["metrics"]
        repository.save_report("sample-report", "Synthetic example report",
                               {key: metrics[key] for key in ("total_orders", "total_sales", "delayed_orders")})
        repository.save_turn("sample-conversation", "01", "كيف أتبع الطلبات المتأخرة؟",
                             "راجعي أسباب التأخير وحددي مسؤول المتابعة.", ["orders-delay"])
    except Exception:
        raise SystemExit("Database initialization failed. Check local connection, migrations and permissions.")
    print("Synthetic schema, knowledge vectors, sample report and sample conversation initialized.")


if __name__ == "__main__":
    main()
