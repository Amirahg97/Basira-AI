from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)
from backend.app.services.business_reasoning_service import (
    BusinessReasoningService,
)
from backend.app.services.store_health_service import (
    StoreHealthService,
)


class BusinessAnalysisService:
    def analyze(self, orders):
        internal = BusinessInsightsEngine().analyze(orders)
        reasoning = BusinessReasoningService().analyze(internal)
        health = StoreHealthService().evaluate(
            internal["metrics"],
            reasoning,
        )
        metrics = internal["metrics"]

        return {
            "metrics": metrics,
            "health": health,
            "risks": reasoning["risks"],
            "opportunities": reasoning["opportunities"],
            "strengths": reasoning["strengths"],
            "weaknesses": reasoning["weaknesses"],
            "priority_actions": reasoning["priority_actions"],
            "recommendations": reasoning["recommendations"],
            "city_rankings": metrics["city_sales_breakdown"],
            "customer_rankings": metrics[
                "customer_sales_breakdown"
            ],
            "_internal": internal,
        }

    @staticmethod
    def public_view(analysis):
        return {
            key: value
            for key, value in analysis.items()
            if key != "_internal"
        }
