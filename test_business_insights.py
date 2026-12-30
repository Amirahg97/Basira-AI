import unittest

from backend.app.agents.management_agent import ManagementAgent
from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)


class BusinessInsightsEngineTests(unittest.TestCase):
    def setUp(self):
        self.orders = [
            {
                "id": 1,
                "customer": "A",
                "status": "Delayed",
                "total": 100,
                "city": "Riyadh",
            },
            {
                "id": 2,
                "customer": "A",
                "status": "Pending",
                "total": 200,
                "city": "Riyadh",
            },
            {
                "id": 3,
                "customer": "B",
                "status": "Shipped",
                "total": 300,
                "city": "Jeddah",
            },
            {
                "id": 4,
                "customer": "B",
                "status": "Shipped",
                "total": 400,
                "city": "Jeddah",
            },
            {
                "id": 5,
                "customer": "C",
                "status": "Shipped",
                "total": 500,
                "city": "Riyadh",
            },
        ]

    def test_computes_required_business_metrics(self):
        metrics = BusinessInsightsEngine().analyze(
            self.orders
        )["metrics"]

        self.assertEqual(metrics["total_orders"], 5)
        self.assertEqual(metrics["total_sales"], 1500)
        self.assertEqual(metrics["average_order_value"], 300)
        self.assertEqual(metrics["delayed_orders"], 1)
        self.assertEqual(
            metrics["delayed_order_percentage"],
            20,
        )
        self.assertEqual(metrics["pending_orders"], 1)
        self.assertEqual(metrics["shipped_orders"], 3)
        self.assertEqual(
            metrics["top_customer_by_sales"],
            {
                "customer": "B",
                "total_sales": 700,
                "order_count": 2,
            },
        )
        self.assertEqual(
            metrics["top_city_by_sales"],
            {
                "city": "Riyadh",
                "total_sales": 800,
                "order_count": 3,
            },
        )
        self.assertEqual(metrics["highest_order"]["id"], 5)
        self.assertEqual(metrics["lowest_order"]["id"], 1)

    def test_detects_risks_and_opportunities(self):
        insights = BusinessInsightsEngine().analyze(
            self.orders
        )
        risk_codes = {
            risk["code"]
            for risk in insights["risks"]
        }
        opportunity_codes = {
            opportunity["code"]
            for opportunity in insights["opportunities"]
        }

        self.assertIn("high_delayed_orders", risk_codes)
        self.assertIn(
            "best_performing_city",
            opportunity_codes,
        )
        self.assertIn(
            "repeat_customer_potential",
            opportunity_codes,
        )

    def test_refunded_orders_are_included_in_return_metrics(self):
        orders = [
            {
                "id": 1,
                "customer": "A",
                "status": "Returned",
                "total": 100,
            },
            {
                "id": 2,
                "customer": "B",
                "status": "Refunded",
                "total": 200,
            },
        ]

        insights = BusinessInsightsEngine().analyze(orders)

        self.assertEqual(insights["metrics"]["returned_orders"], 2)
        self.assertEqual(insights["metrics"]["returned_percentage"], 100)
        self.assertEqual(len(insights["records"]["returned_orders"]), 2)

    def test_detects_concentration_pending_and_no_shipping(self):
        orders = [
            {
                "id": 1,
                "customer": "A",
                "status": "Pending",
                "total": 800,
                "city": "Riyadh",
            },
            {
                "id": 2,
                "customer": "B",
                "status": "Pending",
                "total": 200,
                "city": "Jeddah",
            },
        ]
        insights = BusinessInsightsEngine().analyze(orders)
        risk_codes = {
            risk["code"]
            for risk in insights["risks"]
        }

        self.assertIn("high_pending_orders", risk_codes)
        self.assertIn(
            "customer_sales_concentration",
            risk_codes,
        )
        self.assertIn("no_shipped_orders", risk_codes)
        self.assertIn(
            "strong_average_order_value",
            {
                item["code"]
                for item in insights["opportunities"]
            },
        )

    def test_empty_dataset_returns_safe_metrics_and_risk(self):
        insights = BusinessInsightsEngine().analyze([])
        metrics = insights["metrics"]

        self.assertEqual(metrics["total_orders"], 0)
        self.assertEqual(metrics["total_sales"], 0)
        self.assertEqual(metrics["average_order_value"], 0)
        self.assertIsNone(metrics["highest_order"])
        self.assertIsNone(metrics["lowest_order"])
        self.assertEqual(
            insights["risks"][0]["code"],
            "empty_dataset",
        )
        self.assertEqual(insights["opportunities"], [])

    def test_management_prioritizes_computed_pending_risk(self):
        orders = [
            {
                "id": 1,
                "customer": "A",
                "status": "Pending",
                "total": 100,
                "city": "",
            },
            {
                "id": 2,
                "customer": "B",
                "status": "Shipped",
                "total": 100,
                "city": "",
            },
        ]
        result = ManagementAgent(
            orders,
            [],
        ).recommend_first_decision()

        self.assertEqual(result["priority"], "orders")
        self.assertIn("قيد الانتظار", result["decision"])


if __name__ == "__main__":
    unittest.main()
