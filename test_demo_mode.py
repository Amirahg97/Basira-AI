import json
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.llm_service import LLMUnavailableError


class DemoModeTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def _ask(self, question):
        with patch(
            "backend.app.routes.upload.LLMService",
            side_effect=LLMUnavailableError("unavailable"),
        ):
            return self.client.post(
                "/demo/ask",
                data={"question": question},
            )

    def test_demo_dashboard_uses_complete_store_data_without_upload(self):
        response = self._ask("حلل متجري بالكامل")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["type"], "dashboard")

        metrics = payload["data"]["dashboard"]["metrics"]
        self.assertEqual(metrics["total_orders"], 24)
        self.assertEqual(metrics["total_sales"], 12800)
        self.assertEqual(metrics["delayed_orders"], 5)
        self.assertEqual(metrics["pending_orders"], 3)
        self.assertEqual(metrics["low_stock_product_count"], 3)
        self.assertEqual(metrics["out_of_stock_product_count"], 1)
        self.assertEqual(
            metrics["best_selling_product"]["name"],
            "فلاتر الترشيح",
        )

    def test_demo_status_distribution_accounts_for_all_orders(self):
        dashboard = self._ask("حلل متجري بالكامل").json()["data"]["dashboard"]
        counts = dashboard["order_status_counts"]

        self.assertEqual(counts["processing"], 1)
        self.assertEqual(counts["other"], 0)
        self.assertEqual(sum(counts.values()), dashboard["metrics"]["total_orders"])
        self.assertEqual(dashboard["metrics"]["processing_orders"], 1)

    def test_demo_answers_follow_up_order_questions_without_excel(self):
        response = self._ask("كم عندي طلب متأخر؟")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["type"], "message")
        rendered = json.dumps(payload, ensure_ascii=False)
        self.assertIn("5", rendered)
        self.assertIn("متأخر", rendered)

    def test_demo_sales_answers_follow_the_same_store_facts(self):
        response = self._ask("ما إجمالي المبيعات؟")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["type"], "message")
        self.assertIn(
            "12,800",
            json.dumps(payload, ensure_ascii=False),
        )

    def test_demo_inventory_answers_use_the_prepared_product_data(self):
        response = self._ask("وش أكثر منتج مبيعًا؟")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "فلاتر الترشيح",
            json.dumps(response.json(), ensure_ascii=False),
        )


if __name__ == "__main__":
    unittest.main()
