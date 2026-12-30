from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)


class SalesAgent:
    def __init__(self, orders, business_insights=None):
        self.orders = orders
        self.business_insights = (
            business_insights
            or BusinessInsightsEngine().analyze(orders)
        )

    def analyze_sales(self):
        metrics = self.business_insights["metrics"]
        total_sales = metrics["total_sales"]
        average_order = metrics["average_order_value"]
        highest_order = metrics["highest_order"]

        return {
            "agent": "SalesAgent",
            "total_sales": total_sales,
            "average_order_value": round(average_order, 2),
            "highest_order": highest_order,
            "lowest_order": metrics["lowest_order"],
            "top_customer_by_sales": (
                metrics["top_customer_by_sales"]
            ),
            "top_city_by_sales": metrics["top_city_by_sales"],
            "recommendation": (
                "No sales data is available."
                if not self.orders
                else
                "Increase marketing campaigns."
                if total_sales < 5000
                else "Sales performance is excellent."
            )
        }
