from io import BytesIO
import unittest
from unittest.mock import MagicMock, patch

import pandas as pd
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.excel_service import ExcelService
from backend.app.services.llm_service import LLMUnavailableError


def build_workbook():
    content = BytesIO()

    with pd.ExcelWriter(content, engine="openpyxl") as writer:
        pd.DataFrame(
            [
                {
                    "order_id": 1001,
                    "customer": "Ahmed",
                    "total": 320,
                    "status": "Delayed",
                }
            ]
        ).to_excel(writer, sheet_name="Orders", index=False)
        pd.DataFrame(
            [
                {
                    "name": "Notebook",
                    "stock": 2,
                    "sold": 80,
                }
            ]
        ).to_excel(writer, sheet_name="Products", index=False)

    return content.getvalue()


def build_workbook_without_products():
    content = BytesIO()

    with pd.ExcelWriter(content, engine="openpyxl") as writer:
        pd.DataFrame(
            [
                {
                    "order_id": 1001,
                    "customer": "Ahmed",
                    "total": 320,
                    "status": "Delayed",
                }
            ]
        ).to_excel(writer, sheet_name="Orders", index=False)

    return content.getvalue()


def build_dashboard_workbook(include_products=True, delayed=True, extra_statuses=()):
    content = BytesIO()
    statuses = [
        "Completed",
        "Pending",
        "Cancelled",
        "Returned",
    ]

    if delayed:
        statuses.append("Delayed")
    else:
        statuses.append("Completed")

    statuses.extend(extra_statuses)

    orders = [
        {
            "order_id": 2000 + index,
            "customer": f"Customer {index}",
            "total": 100 * index,
            "status": status,
        }
        for index, status in enumerate(statuses, start=1)
    ]

    with pd.ExcelWriter(content, engine="openpyxl") as writer:
        pd.DataFrame(orders).to_excel(
            writer,
            sheet_name="Orders",
            index=False,
        )

        if include_products:
            pd.DataFrame(
                [
                    {
                        "name": "Best Seller",
                        "stock": 4,
                        "sold": 80,
                    },
                    {
                        "name": "Sold Out",
                        "stock": 0,
                        "sold": 20,
                    },
                    {
                        "name": "Healthy",
                        "stock": 30,
                        "sold": 10,
                    },
                ]
            ).to_excel(
                writer,
                sheet_name="Products",
                index=False,
            )

    return content.getvalue()


def build_nonstandard_sales_export():
    content = BytesIO()

    with pd.ExcelWriter(content, engine="openpyxl") as writer:
        pd.DataFrame(
            [
                {
                    "Customer Full Name": "Maha",
                    "Order Number": "A-10",
                    "Order Statuz": "Delayed",
                    "Gross Revenue": 760,
                    "Internal Comment": "must be ignored",
                }
            ]
        ).to_excel(
            writer,
            sheet_name="Platform Export",
            index=False,
        )

    return content.getvalue()


class UploadRouteTests(unittest.TestCase):
    def setUp(self):
        # Explicit compatibility mode for isolated legacy workbook regression tests.
        env = patch.dict("os.environ", {"BASIRA_LOCAL_WORKBOOKS": "1", "BASIRA_AUTH_DATABASE_URL": ""})
        env.start()
        self.addCleanup(env.stop)

    def _dashboard_response(self, workbook):
        with patch(
            "backend.app.routes.upload.LLMService",
            side_effect=LLMUnavailableError("unavailable"),
        ):
            return TestClient(app, client=("127.0.0.1", 50000)).post(
                "/upload/ask",
                data={"question": "حلل المتجر"},
                files={
                    "file": (
                        "store.xlsx",
                        workbook,
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

    def test_dashboard_exposes_numeric_workbook_metrics(self):
        response = self._dashboard_response(
            build_dashboard_workbook()
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        dashboard = payload["data"]["dashboard"]
        metrics = dashboard["metrics"]

        self.assertEqual(payload["type"], "dashboard")
        self.assertEqual(metrics["total_sales"], 1500)
        self.assertEqual(metrics["average_order_value"], 300)
        self.assertEqual(metrics["highest_order"]["value"], 500)
        self.assertEqual(metrics["total_orders"], 5)
        self.assertEqual(metrics["completed_orders"], 1)
        self.assertEqual(metrics["pending_orders"], 1)
        self.assertEqual(metrics["delayed_orders"], 1)
        self.assertEqual(metrics["cancelled_orders"], 1)
        self.assertEqual(metrics["returned_orders"], 1)
        self.assertEqual(metrics["low_stock_product_count"], 1)
        self.assertEqual(metrics["out_of_stock_product_count"], 1)
        self.assertEqual(
            metrics["best_selling_product"]["name"],
            "Best Seller",
        )
        self.assertEqual(metrics["inventory_risk_level"], "High")
        self.assertEqual(
            dashboard["order_status_counts"],
            {
                "completed": 1,
                "pending": 1,
                "processing": 0,
                "other": 0,
                "delayed": 1,
                "cancelled": 1,
                "returned": 1,
            },
        )

    def test_dashboard_accounts_for_processing_and_unrecognized_statuses(self):
        response = self._dashboard_response(
            build_dashboard_workbook(extra_statuses=("Processing", "Awaiting review"))
        )
        self.assertEqual(response.status_code, 200)
        dashboard = response.json()["data"]["dashboard"]
        self.assertEqual(dashboard["order_status_counts"]["processing"], 1)
        self.assertEqual(dashboard["order_status_counts"]["other"], 1)
        self.assertEqual(
            sum(dashboard["order_status_counts"].values()),
            dashboard["metrics"]["total_orders"],
        )

    def test_dashboard_recommendations_follow_detected_conditions(self):
        response = self._dashboard_response(
            build_dashboard_workbook()
        )
        recommendations = response.json()["data"]["dashboard"][
            "recommendations"
        ]
        titles = {
            recommendation["title"]
            for recommendation in recommendations
        }

        self.assertIn("معالجة الطلبات المتأخرة", titles)
        self.assertIn("مراجعة أسباب إلغاء الطلبات", titles)
        self.assertIn("تحليل الطلبات المرتجعة", titles)
        self.assertIn("متابعة المنتجات منخفضة المخزون", titles)
        self.assertIn("إعادة توفير المنتجات النافدة", titles)
        self.assertTrue(
            all(
                recommendation["priority"]
                in {"high", "medium", "low"}
                and recommendation["category"]
                in {
                    "orders",
                    "sales",
                    "inventory",
                    "shipping",
                    "general",
                }
                for recommendation in recommendations
            )
        )

    def test_dashboard_with_no_delays_reports_zero(self):
        response = self._dashboard_response(
            build_dashboard_workbook(delayed=False)
        )
        dashboard = response.json()["data"]["dashboard"]

        self.assertEqual(
            dashboard["order_status_counts"]["delayed"],
            0,
        )
        self.assertNotIn(
            "معالجة الطلبات المتأخرة",
            {
                item["title"]
                for item in dashboard["recommendations"]
            },
        )

    def test_dashboard_without_products_uses_safe_inventory_fallback(self):
        response = self._dashboard_response(
            build_dashboard_workbook(include_products=False)
        )
        payload = response.json()["data"]
        dashboard = payload["dashboard"]

        self.assertFalse(dashboard["inventory"]["available"])
        self.assertEqual(
            dashboard["metrics"]["low_stock_product_count"],
            0,
        )
        self.assertEqual(
            dashboard["metrics"]["out_of_stock_product_count"],
            0,
        )
        self.assertIsNone(
            dashboard["metrics"]["best_selling_product"]
        )
        self.assertEqual(
            dashboard["metrics"]["inventory_risk_level"],
            "Not Available",
        )
        self.assertEqual(
            payload["ملخص المخزون"]["مستوى الخطورة"],
            "غير متاح",
        )

    def test_upload_insights_endpoint_exposes_metrics(self):
        client = TestClient(app, client=("127.0.0.1", 50000))
        response = client.post(
            "/upload/insights",
            files={
                "file": (
                    "store.xlsx",
                    build_workbook(),
                    (
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["metrics"]["total_orders"], 1)
        self.assertEqual(payload["metrics"]["total_sales"], 320)
        self.assertEqual(payload["metrics"]["delayed_orders"], 1)
        self.assertIn("risks", payload)
        self.assertIn("opportunities", payload)
        self.assertNotIn("records", payload)

    def test_nonstandard_layout_reaches_existing_sales_agent(self):
        client = TestClient(app, client=("127.0.0.1", 50000))

        with patch(
            "backend.app.routes.upload.LLMService",
            side_effect=LLMUnavailableError("unavailable"),
        ):
            response = client.post(
                "/upload/ask",
                data={"question": "ما إجمالي المبيعات؟"},
                files={
                    "file": (
                        "export.xlsx",
                        build_nonstandard_sales_export(),
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["type"], "message")
        self.assertEqual(payload["data"]["category"], "sales")
        self.assertEqual(
            payload["data"]["details"]["إجمالي المبيعات"],
            "760 ريال",
        )
        self.assertEqual(
            payload["data"]["details"]["أعلى طلب"],
            "Maha",
        )

    def test_management_question_returns_deterministic_decision(self):
        client = TestClient(app, client=("127.0.0.1", 50000))

        with patch(
            "backend.app.routes.upload.LLMService"
        ) as llm_service:
            response = client.post(
                "/upload/ask",
                data={
                    "question": (
                        "لو كنت مدير المتجر، وش أول قرار بتتخذه "
                        "بناءً على البيانات الحالية؟"
                    )
                },
                files={
                    "file": (
                        "store.xlsx",
                        build_workbook(),
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["type"], "message")
        self.assertEqual(
            payload["data"]["category"],
            "management",
        )
        self.assertEqual(
            payload["data"]["details"]["القرار الأول"],
            "ارتفاع الطلبات المتأخرة",
        )
        self.assertEqual(
            set(payload["data"]["details"]),
            {
                "القرار الأول",
                "سبب القرار",
                "الإجراء الفوري",
                "الأثر المتوقع",
            },
        )
        llm_service.assert_not_called()

    def test_unrelated_question_skips_agents_and_codex(self):
        client = TestClient(app, client=("127.0.0.1", 50000))

        with patch(
            "backend.app.routes.upload.LLMService"
        ) as llm_service, patch(
            "backend.app.routes.upload.OrdersAgent"
        ) as orders_agent, patch(
            "backend.app.routes.upload.SalesAgent"
        ) as sales_agent, patch(
            "backend.app.routes.upload.InventoryAgent"
        ) as inventory_agent:
            response = client.post(
                "/upload/ask",
                data={"question": "Who won the World Cup?"},
                files={
                    "file": (
                        "store.xlsx",
                        build_workbook(),
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["type"], "message")
        self.assertEqual(payload["data"]["category"], "general")
        self.assertIn(
            "بيانات المتجر",
            payload["data"]["summary"],
        )
        llm_service.assert_not_called()
        orders_agent.assert_not_called()
        sales_agent.assert_not_called()
        inventory_agent.assert_not_called()

    def test_delayed_question_uses_computed_deterministic_result(self):
        client = TestClient(app, client=("127.0.0.1", 50000))
        enhanced_response = {
            "type": "message",
            "data": {
                "title": "تحليل الطلبات",
                "category": "orders",
                "risk_level": "مرتفع",
                "summary": "صياغة عربية محسنة.",
                "details": {},
                "recommendations": ["تابع الطلب المتأخر."],
            },
        }
        service = MagicMock()
        service.enhance_response.return_value = enhanced_response

        with patch(
            "backend.app.routes.upload.LLMService",
            return_value=service,
        ):
            response = client.post(
                "/upload/ask",
                data={"question": "كم طلب متأخر؟"},
                files={
                    "file": (
                        "store.xlsx",
                        build_workbook(),
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["data"]["category"], "orders")
        self.assertIn("1", payload["data"]["summary"])
        self.assertIn("100.0%", payload["data"]["summary"])
        service.enhance_response.assert_not_called()

    def test_rule_based_fallback_preserves_contract(self):
        client = TestClient(app, client=("127.0.0.1", 50000))

        with patch(
            "backend.app.routes.upload.LLMService",
            side_effect=LLMUnavailableError("unavailable"),
        ):
            response = client.post(
                "/upload/ask",
                data={"question": "كم طلب متأخر؟"},
                files={
                    "file": (
                        "store.xlsx",
                        build_workbook(),
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["type"], "message")
        self.assertEqual(payload["data"]["category"], "orders")
        self.assertIn("summary", payload["data"])
        self.assertIn("details", payload["data"])
        self.assertIn("recommendations", payload["data"])

    def test_products_sheet_is_optional(self):
        client = TestClient(app, client=("127.0.0.1", 50000))

        with patch(
            "backend.app.routes.upload.LLMService",
            side_effect=LLMUnavailableError("unavailable"),
        ):
            response = client.post(
                "/upload/ask",
                data={"question": "حلل المتجر"},
                files={
                    "file": (
                        "store.xlsx",
                        build_workbook_without_products(),
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["type"], "dashboard")

    def test_cancelled_question_returns_specific_deterministic_answer(self):
        workbook = build_dashboard_workbook()

        with patch("backend.app.routes.upload.LLMService") as llm_service:
            response = TestClient(app, client=("127.0.0.1", 50000)).post(
                "/upload/ask",
                data={"question": "كم عدد الطلبات الملغية؟"},
                files={
                    "file": (
                        "store.xlsx",
                        workbook,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["category"], "orders")
        self.assertIn("الطلبات الملغاة", data["summary"])
        self.assertEqual(data["details"]["الطلبات الملغاة"], 1)
        llm_service.assert_not_called()

    def test_uploaded_city_is_detected_without_static_city_list(self):
        workbook = BytesIO()

        with pd.ExcelWriter(workbook, engine="openpyxl") as writer:
            pd.DataFrame(
                [
                    {
                        "order_id": 1,
                        "customer": "Maha",
                        "total": 760,
                        "status": "Completed",
                        "city": "القصيم",
                    }
                ]
            ).to_excel(writer, sheet_name="Orders", index=False)

        response = TestClient(app, client=("127.0.0.1", 50000)).post(
            "/upload/ask",
            data={"question": "كم مبيعات القصيم؟"},
            files={
                "file": (
                    "store.xlsx",
                    workbook.getvalue(),
                    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["category"], "city")
        self.assertIn("القصيم", data["summary"])
        self.assertIn("760", data["summary"])

    def test_upload_endpoint_rejects_oversized_workbook(self):
        workbook = build_workbook()

        with patch.object(ExcelService, "MAX_UPLOAD_BYTES", len(workbook) - 1):
            response = TestClient(app, client=("127.0.0.1", 50000)).post(
                "/upload/ask",
                data={"question": "حلل المتجر"},
                files={
                    "file": (
                        "store.xlsx",
                        workbook,
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    )
                },
            )

        self.assertEqual(response.status_code, 413)
        self.assertIn("الحد المسموح", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
