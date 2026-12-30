import os
import unittest

from fastapi.testclient import TestClient

from backend.app.agents.inventory_agent import InventoryAgent
from backend.app.agents.orders_agent import OrdersAgent
from backend.app.agents.sales_agent import SalesAgent
from backend.app.main import app
from backend.app.router.query_router import QueryRouter
from backend.app.services.data_service import DataService
from backend.app.services.response_formatter import ResponseFormatter


class QueryRouterTests(unittest.TestCase):
    def setUp(self):
        self.router = QueryRouter()

    def test_routes_supported_intents_deterministically(self):
        cases = {
            "كم طلب متأخر؟": "OrdersAgent",
            "ما إجمالي المبيعات؟": "SalesAgent",
            "ما المنتجات منخفضة المخزون؟": "InventoryAgent",
            "ما أفضل مدينة من حيث المبيعات؟": (
                "CityAnalyticsAgent"
            ),
            "كم مبيعات الرياض؟": "CityAnalyticsAgent",
            "حلل متجري بالكامل": "All",
            "كيف حال متجري؟": "All",
            "How is my store doing?": "All",
            (
                "لو كنت مدير المتجر، وش أول قرار بتتخذه "
                "بناءً على البيانات الحالية؟"
            ): "ManagementAgent",
            "سؤال عام": "Unsupported",
            "Who won the World Cup?": "Unsupported",
        }

        for question, expected in cases.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.router.select_agent(question),
                    expected,
                )


class DeterministicAgentTests(unittest.TestCase):
    def test_agents_calculate_expected_facts(self):
        orders = [
            {
                "customer": "A",
                "total": 100,
                "status": "Delayed",
            },
            {
                "customer": "B",
                "total": 300,
                "status": "Shipped",
            },
        ]
        products = [
            {"name": "P1", "stock": 5, "sold": 20},
            {"name": "P2", "stock": 40, "sold": 10},
        ]

        orders_result = OrdersAgent(orders).analyze_delays()
        sales_result = SalesAgent(orders).analyze_sales()
        inventory_result = InventoryAgent(
            products
        ).analyze_inventory()

        self.assertEqual(orders_result["risk_level"], "High")
        self.assertEqual(sales_result["total_sales"], 400)
        self.assertEqual(sales_result["average_order_value"], 200)
        self.assertEqual(
            sales_result["highest_order"]["customer"],
            "B",
        )
        self.assertEqual(
            inventory_result["best_selling_product"]["name"],
            "P1",
        )
        self.assertEqual(
            len(inventory_result["low_stock_products"]),
            1,
        )

    def test_formatter_contract_for_all_response_types(self):
        formatter = ResponseFormatter()
        message = formatter.format(
            {
                "selected_agent": "SalesAgent",
                "result": SalesAgent(
                    [
                        {
                            "customer": "A",
                            "total": 6000,
                            "status": "Shipped",
                        }
                    ]
                ).analyze_sales(),
            }
        )
        dashboard = formatter.format(
            {
                "store_status": "Analyzed",
                "results": {
                    "orders": OrdersAgent([]).analyze_delays(),
                    "sales": SalesAgent([]).analyze_sales(),
                    "inventory": InventoryAgent(
                        []
                    ).analyze_inventory(),
                },
            }
        )

        self.assertEqual(message["type"], "message")
        self.assertEqual(message["data"]["category"], "sales")
        self.assertEqual(dashboard["type"], "dashboard")
        self.assertIn("ملخص الطلبات", dashboard["data"])
        self.assertIn("ملخص المبيعات", dashboard["data"])
        self.assertIn("ملخص المخزون", dashboard["data"])


class RuntimePathTests(unittest.TestCase):
    def test_json_data_loads_outside_repository_cwd(self):
        original_cwd = os.getcwd()

        try:
            os.chdir("/")
            self.assertTrue(DataService.load_orders())
            self.assertTrue(DataService.load_products())
        finally:
            os.chdir(original_cwd)


class ReadOnlyEndpointTests(unittest.TestCase):
    def test_bundled_data_endpoints(self):
        client = TestClient(app)

        self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(client.get("/orders").status_code, 200)
        self.assertEqual(
            client.get("/orders/delayed").status_code,
            200,
        )
        self.assertEqual(
            client.get("/dashboard/summary").status_code,
            200,
        )
        self.assertEqual(client.get("/insights").status_code, 200)
        response = client.get(
            "/ask",
            params={"question": "كم طلب متأخر؟"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["type"], "message")

        unrelated = client.get(
            "/ask",
            params={"question": "Who won the World Cup?"},
        )
        self.assertEqual(unrelated.status_code, 200)
        self.assertEqual(unrelated.json()["type"], "message")
        self.assertEqual(
            unrelated.json()["data"]["category"],
            "general",
        )
        self.assertNotIn(
            "ملخص المبيعات",
            unrelated.json()["data"],
        )


if __name__ == "__main__":
    unittest.main()
