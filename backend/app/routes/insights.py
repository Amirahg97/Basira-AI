from fastapi import APIRouter
from backend.app.services.data_service import DataService
from backend.app.agents.orchestrator import StorePilotOrchestrator

router = APIRouter()


@router.get("/insights")
def merchant_insights():
    orders = DataService.load_orders()

    orchestrator = StorePilotOrchestrator(orders)

    return orchestrator.analyze_store()