from fastapi import APIRouter
from backend.app.services.data_service import DataService
from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)

router = APIRouter()


@router.get("/dashboard/summary")
def dashboard_summary():
    orders = DataService.load_orders()
    metrics = BusinessInsightsEngine().analyze(orders)["metrics"]

    return {
        "total_orders": metrics["total_orders"],
        "total_sales": metrics["total_sales"],
        "delayed_orders_count": metrics["delayed_orders"],
        "completion_rate": metrics["completion_rate"],
    }
