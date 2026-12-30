from fastapi import APIRouter
from backend.app.services.data_service import DataService
from backend.app.agents.orchestrator import StorePilotOrchestrator
from backend.app.services.response_formatter import ResponseFormatter
from backend.app.services.business_analysis_service import (
    BusinessAnalysisService,
)
from backend.app.services.business_response_service import (
    BusinessResponseService,
)
from backend.app.services.question_router_service import (
    BusinessQuestionRouter,
)

router = APIRouter()


@router.get("/ask")
def ask(question: str):

    orders = DataService.load_orders()
    products = DataService.load_products()
    semantic_route = BusinessQuestionRouter().route(
        question,
        known_cities=(order.get("city", "") for order in orders),
    )

    if semantic_route["intent"] not in {
        "inventory_analysis",
        "store_summary",
    }:
        analysis = BusinessAnalysisService().analyze(orders)

        return BusinessResponseService().generate(
            question,
            semantic_route,
            analysis,
            orders,
            products,
        )

    orchestrator = StorePilotOrchestrator(orders)
    formatter = ResponseFormatter()

    result = orchestrator.route_question(question)

    return formatter.format(result)
