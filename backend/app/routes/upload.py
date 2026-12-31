from fastapi import APIRouter, File, Form, UploadFile
from backend.app.config import local_workbooks_only

from backend.app.agents.inventory_agent import InventoryAgent
from backend.app.agents.city_analytics_agent import (
    CityAnalyticsAgent,
)
from backend.app.agents.management_agent import ManagementAgent
from backend.app.agents.orders_agent import OrdersAgent
from backend.app.agents.sales_agent import SalesAgent
from backend.app.router.query_router import QueryRouter
from backend.app.services.excel_service import ExcelService
from backend.app.services.data_service import DataService
from backend.app.services.llm_service import (
    LLMService,
    LLMUnavailableError,
)
from backend.app.services.response_formatter import ResponseFormatter
from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)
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


@router.post("/upload/ask")
async def upload_and_ask(
    question: str = Form(..., min_length=1, max_length=1200),
    file: UploadFile = File(...),
):
    store_data = await ExcelService.read_store_file(file)

    orders = ExcelService.to_agent_orders(store_data["orders"])
    products = store_data["products"]

    return _analyze_store(question, orders, products, allow_llm=local_workbooks_only())


@router.post("/demo/ask")
def ask_demo_store(question: str = Form(..., min_length=1, max_length=1200)):
    store_data = DataService.load_demo_store()

    return _analyze_store(
        question,
        store_data["orders"],
        store_data["products"],
        allow_llm=False,
    )


def _analyze_store(question, orders, products, allow_llm=True):
    business_insights = BusinessInsightsEngine().analyze(orders)

    selected_agent = QueryRouter().select_agent(question)
    formatter = ResponseFormatter()
    semantic_route = BusinessQuestionRouter().route(
        question,
        known_cities=(order.get("city", "") for order in orders),
    )
    advanced_intents = {
        "store_health",
        "opportunities",
        "risks",
        "strengths",
        "weaknesses",
        "performance_analysis",
        "comparison",
        "executive_report",
        "kpi_analysis",
        "city_analysis",
        "city_ranking",
        "city_specific",
        "customer_analysis",
        "customer_ranking",
        "customer_specific",
        "management_decision",
        "priority_action",
        "recommendations",
        "trend_analysis",
        "delayed_orders",
        "pending_orders",
        "cancelled_orders",
        "returned_orders",
        "status_analysis",
        "order_analysis",
        "completion_rate",
        "sales_analysis",
        "store_summary",
        "unrelated",
    }
    legacy_dashboard_requested = any(
        phrase in question.casefold()
        for phrase in (
            "حلل متجري",
            "حلل المتجر",
            "تحليل كامل",
            "حلل كل شيء",
            "analyze my store",
            "complete analysis",
        )
    )

    if (
        semantic_route["intent"] in advanced_intents
        and not legacy_dashboard_requested
    ):
        analysis = BusinessAnalysisService().analyze(orders)

        return BusinessResponseService().generate(
            question,
            semantic_route,
            analysis,
            orders,
            products,
        )

    if selected_agent == "OrdersAgent":
        result = {
            "selected_agent": "OrdersAgent",
            "result": OrdersAgent(
                orders,
                business_insights,
            ).analyze_delays(),
        }
    elif selected_agent == "SalesAgent":
        result = {
            "selected_agent": "SalesAgent",
            "result": SalesAgent(
                orders,
                business_insights,
            ).analyze_sales(),
        }
    elif selected_agent == "InventoryAgent":
        result = {
            "selected_agent": "InventoryAgent",
            "result": InventoryAgent(products).analyze_inventory(),
        }
    elif selected_agent == "ManagementAgent":
        return formatter.format(
            {
                "selected_agent": "ManagementAgent",
                "result": ManagementAgent(
                    orders,
                    products,
                    business_insights,
                ).recommend_first_decision(),
            }
        )
    elif selected_agent == "CityAnalyticsAgent":
        return formatter.format(
            {
                "selected_agent": "CityAnalyticsAgent",
                "result": CityAnalyticsAgent(
                    orders,
                    question,
                    business_insights,
                ).analyze(),
            }
        )
    elif selected_agent == "All":
        result = {
            "store_status": "Analyzed",
            "agents_used": [
                "OrdersAgent",
                "SalesAgent",
                "InventoryAgent",
            ],
            "results": {
                "orders": OrdersAgent(
                    orders,
                    business_insights,
                ).analyze_delays(),
                "sales": SalesAgent(
                    orders,
                    business_insights,
                ).analyze_sales(),
                "inventory": InventoryAgent(products).analyze_inventory(),
            },
            "business_insights": (
                BusinessInsightsEngine.public_view(
                    business_insights
                )
            ),
        }
    else:
        return formatter.format(
            {
                "selected_agent": "Unsupported",
                "result": {},
            }
        )

    fallback_response = formatter.format(result)

    if not allow_llm:
        return fallback_response

    try:
        return LLMService().enhance_response(
            question,
            result,
            fallback_response,
        )
    except LLMUnavailableError:
        return fallback_response


@router.post("/upload/insights")
async def upload_business_insights(
    file: UploadFile = File(...),
):
    store_data = await ExcelService.read_store_file(file)
    orders = ExcelService.to_agent_orders(store_data["orders"])

    analysis = BusinessAnalysisService().analyze(orders)

    return BusinessAnalysisService.public_view(analysis)
