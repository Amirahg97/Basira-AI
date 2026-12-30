import unittest

from backend.app.agents.management_agent import ManagementAgent
from backend.app.services.response_formatter import ResponseFormatter


def format_management(orders, products):
    result = ManagementAgent(
        orders,
        products,
    ).recommend_first_decision()

    return result, ResponseFormatter().format(
        {
            "selected_agent": "ManagementAgent",
            "result": result,
        }
    )


class ManagementDecisionTests(unittest.TestCase):
    def test_response_has_one_clear_first_decision(self):
        result, response = format_management(
            [
                {
                    "customer": "Ahmed",
                    "total": 300,
                    "status": "Delayed",
                }
            ],
            [{"name": "Notebook", "stock": 2, "sold": 20}],
        )

        self.assertEqual(result["priority"], "orders")
        self.assertEqual(response["type"], "message")
        self.assertEqual(
            response["data"]["category"],
            "management",
        )
        self.assertEqual(
            set(response["data"]["details"]),
            {
                "القرار الأول",
                "سبب القرار",
                "الإجراء الفوري",
                "الأثر المتوقع",
            },
        )
        summary = response["data"]["summary"]
        self.assertEqual(summary.count("الأولوية الإدارية"), 1)
        self.assertNotIn(result["decision"], summary)

    def test_priority_is_orders_then_inventory_then_sales(self):
        orders = [
            {
                "customer": "Ahmed",
                "total": 300,
                "status": "Delayed",
            }
        ]
        products = [
            {"name": "Notebook", "stock": 1, "sold": 20}
        ]

        orders_first, _ = format_management(orders, products)
        inventory_first, _ = format_management(
            [
                {
                    "customer": "Sara",
                    "total": 300,
                    "status": "Shipped",
                }
            ],
            products,
        )
        sales_first, _ = format_management(
            [
                {
                    "customer": "Sara",
                    "total": 300,
                    "status": "Shipped",
                }
            ],
            [
                {
                    "name": "Notebook",
                    "stock": 40,
                    "sold": 20,
                }
            ],
        )

        self.assertEqual(orders_first["priority"], "orders")
        self.assertEqual(
            inventory_first["priority"],
            "inventory",
        )
        self.assertEqual(sales_first["priority"], "sales")

    def test_decision_uses_only_supplied_entities_and_numbers(self):
        result, response = format_management(
            [
                {
                    "customer": "Maha",
                    "total": 760,
                    "status": "Delayed",
                }
            ],
            [{"name": "Mug", "stock": 8, "sold": 52}],
        )
        rendered = str(response)

        self.assertIn("مها", rendered)
        self.assertNotIn("Maha", rendered)
        self.assertEqual(
            result["decision"],
            "معالجة الطلب المتأخر للعميلة مها قبل أي مبادرة أخرى.",
        )
        self.assertEqual(
            result["immediate_action"],
            [
                "التواصل مع العميلة مها فورًا.",
                "مراجعة حالة الشحن مع شركة التوصيل.",
                "تحديد موعد واضح لتسليم الطلب.",
                "تحديث العميلة بحالة الطلب.",
            ],
        )
        self.assertEqual(
            result["expected_impact"],
            (
                "تقليل احتمالية الشكوى أو الإلغاء، وتحسين سرعة معالجة "
                "الطلب وتجربة العميلة."
            ),
        )
        self.assertNotIn("Ahmed", rendered)
        self.assertNotIn("Notebook", rendered)
        self.assertEqual(
            result["decision"],
            response["data"]["details"]["القرار الأول"],
        )
        self.assertEqual(
            result["reason"],
            response["data"]["details"]["سبب القرار"],
        )

    def test_empty_datasets_request_more_data(self):
        result, response = format_management([], [])

        self.assertEqual(result["priority"], "data")
        self.assertEqual(result["risk_level"], "Low")
        self.assertIn(
            "استكمال بيانات",
            response["data"]["details"]["القرار الأول"],
        )
        self.assertEqual(
            response["data"]["recommendations"],
            [],
        )


if __name__ == "__main__":
    unittest.main()
