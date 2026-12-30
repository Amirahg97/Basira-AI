from backend.app.services.business_reasoning_service import (
    BusinessRuleConfig,
)
from backend.app.services.business_formatter import BusinessFormatter


class StoreHealthService:
    """Transparent health score based on operational risk components."""

    def evaluate(self, metrics, reasoning):
        if metrics["total_orders"] == 0:
            return {
                "health_status": "Needs Attention",
                "health_score": 0,
                "confidence": "Low",
                "reasons": [
                    "لا توجد بيانات كافية لتقييم صحة المتجر."
                ],
                "positive_indicators": [],
                "negative_indicators": [
                    "إجمالي الطلبات يساوي صفرًا."
                ],
                "top_priorities": [
                    "رفع بيانات طلبات مكتملة."
                ],
                "score_components": {
                    "base_score": 100,
                    "data_availability_penalty": 100,
                },
            }

        components = {"base_score": 100}
        score = 100

        delayed_penalty = min(
            30,
            metrics["delayed_order_percentage"] * 0.75,
        )
        open_penalty = min(
            25,
            metrics["open_order_percentage"] * 0.4,
        )
        cancellation_penalty = min(
            20,
            metrics["cancellation_rate"] * 0.75,
        )
        concentration_penalty = (
            10
            if metrics[
                "customer_sales_concentration_percentage"
            ] >= BusinessRuleConfig.CUSTOMER_CONCENTRATION_HIGH
            else 0
        )
        completion_penalty = (
            25 if metrics["completed_orders"] == 0 else 0
        )

        components.update(
            {
                "delayed_penalty": round(delayed_penalty, 2),
                "open_orders_penalty": round(open_penalty, 2),
                "cancellation_penalty": round(
                    cancellation_penalty,
                    2,
                ),
                "sales_concentration_penalty": (
                    concentration_penalty
                ),
                "no_completion_penalty": completion_penalty,
            }
        )
        score -= (
            delayed_penalty
            + open_penalty
            + cancellation_penalty
            + concentration_penalty
            + completion_penalty
        )
        score = max(0, min(100, round(score)))

        if score >= 80:
            status = "Healthy"
        elif score >= 60:
            status = "Moderate"
        elif score >= 40:
            status = "Needs Attention"
        else:
            status = "Critical"

        if metrics["total_orders"] < 5:
            confidence = "Low"
            if status in {"Healthy", "Critical"}:
                status = "Moderate"
        elif metrics["total_orders"] < 20:
            confidence = "Medium"
        else:
            confidence = "High"

        negative = [
            item["supporting_metric"]
            for item in reasoning["risks"]
            if item["priority"] in {"Critical", "High", "Medium"}
        ]
        positive = [
            item["supporting_metric"]
            for item in reasoning["strengths"]
        ]
        priorities = BusinessFormatter.deduplicate([
            item["recommended_action"]
            for item in reasoning["priority_actions"]
            if item["priority"] in {"Critical", "High"}
        ])[:3]

        return {
            "health_status": status,
            "health_score": score,
            "confidence": confidence,
            "reasons": [
                (
                    f"معدل إكمال الطلبات "
                    f"{BusinessFormatter.percentage(metrics['completion_rate'])}."
                ),
                (
                    f"نسبة الطلبات المتأخرة "
                    f"{BusinessFormatter.percentage(metrics['delayed_order_percentage'])}."
                ),
                (
                    f"نسبة الطلبات المفتوحة "
                    f"{BusinessFormatter.percentage(metrics['open_order_percentage'])}."
                ),
            ],
            "positive_indicators": positive,
            "negative_indicators": negative,
            "top_priorities": priorities,
            "score_components": components,
        }
