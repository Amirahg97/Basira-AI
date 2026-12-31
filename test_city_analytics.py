from io import BytesIO
import unittest
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient

from backend.app.agents.city_analytics_agent import (
    CityAnalyticsAgent,
)
from backend.app.main import app
from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)
from backend.app.services.response_formatter import ResponseFormatter
from backend.app.services.question_router_service import (
    BusinessQuestionRouter,
)
from backend.app.router.query_router import QueryRouter


CITY_ORDERS = [
    {"id": 1, "customer": "A", "status": "Shipped", "total": 850, "city": "Riyadh"},
    {"id": 2, "customer": "B", "status": "Shipped", "total": 300, "city": "Riyadh"},
    {"id": 3, "customer": "C", "status": "Pending", "total": 780, "city": "Riyadh"},
    {"id": 4, "customer": "D", "status": "Shipped", "total": 420, "city": "Jeddah"},
    {"id": 5, "customer": "E", "status": "Shipped", "total": 2100, "city": "Jeddah"},
    {"id": 6, "customer": "F", "status": "Shipped", "total": 1250, "city": "Dammam"},
    {"id": 7, "customer": "G", "status": "Shipped", "total": 990, "city": "Makkah"},
    {"id": 8, "customer": "H", "status": "Shipped", "total": 150, "city": "Abha"},
]


def city_workbook():
    content = BytesIO()

    with pd.ExcelWriter(content, engine="openpyxl") as writer:
        pd.DataFrame(
            [
                {
                    "Order ID": order["id"],
                    "Customer": order["customer"],
                    "Status": order["status"],
                    "Sales": order["total"],
                    "City": order["city"],
                }
                for order in CITY_ORDERS
            ]
        ).to_excel(writer, sheet_name="Export", index=False)

    return content.getvalue()


def city_response(question):
    insights = BusinessInsightsEngine().analyze(CITY_ORDERS)
    result = CityAnalyticsAgent(
        CITY_ORDERS,
        question,
        insights,
    ).analyze()

    return insights, ResponseFormatter().format(
        {
            "selected_agent": "CityAnalyticsAgent",
            "result": result,
        }
    )


class CityAnalyticsTests(unittest.TestCase):
    def setUp(self):
        # Explicit compatibility mode for isolated legacy workbook regression tests.
        env = patch.dict("os.environ", {"BASIRA_LOCAL_WORKBOOKS": "1", "BASIRA_AUTH_DATABASE_URL": ""})
        env.start()
        self.addCleanup(env.stop)

    CITY_RANKING_VARIATIONS = [
        "أكثر مدينة من ناحية المبيعات",
        "أعلى مدينة مبيعات",
        "المدينة الأعلى مبيعًا",
        "المدينة الأكثر مبيعات",
        "أفضل مدينة بالمبيعات",
        "أي مدينة حققت أعلى مبيعات",
        "أكثر مدينة باعت",
        "أعلى مدينة من حيث الإيرادات",
        "المدينة الأولى بالمبيعات",
        "Which city has the highest sales?",
        "What is the highest-selling city?",
        "Which city generated the most revenue?",
        "What is the best-performing city by sales?",
        "Which city sold the most?",
        "What is the leading city by revenue?",
    ]

    def test_city_sales_metrics_match_expected_dataset(self):
        metrics = BusinessInsightsEngine().analyze(
            CITY_ORDERS
        )["metrics"]

        self.assertEqual(
            metrics["top_city_by_sales"]["city"],
            "Jeddah",
        )
        self.assertEqual(metrics["top_city_sales"], 2520)
        self.assertEqual(
            {
                item["city"]: item["total_sales"]
                for item in metrics["city_sales_breakdown"]
            },
            {
                "Riyadh": 1930,
                "Jeddah": 2520,
                "Dammam": 1250,
                "Makkah": 990,
                "Abha": 150,
            },
        )

    def test_top_city_question_returns_exact_city_and_sales(self):
        _, response = city_response(
            "ما أفضل مدينة من حيث المبيعات؟"
        )

        self.assertEqual(response["data"]["category"], "city")
        self.assertEqual(
            response["data"]["summary"],
            (
                "أفضل مدينة من حيث المبيعات هي جدة، "
                "بإجمالي مبيعات 2,520 ريال."
            ),
        )
        self.assertEqual(
            len(response["data"]["recommendations"]),
            1,
        )
        self.assertNotIn("أعلى طلب", response["data"]["details"])
        self.assertNotIn("العميل", response["data"]["details"])

    def test_specific_city_ranking_and_order_count_questions(self):
        _, riyadh = city_response("كم مبيعات الرياض؟")
        _, ranking = city_response("رتب المدن حسب المبيعات.")
        _, order_count = city_response(
            "أي مدينة لديها أكبر عدد طلبات؟"
        )

        self.assertEqual(
            riyadh["data"]["summary"],
            "إجمالي مبيعات الرياض هو 1,930 ريال.",
        )
        self.assertEqual(
            ranking["data"]["details"]["ترتيب المدن"][0][
                "المدينة"
            ],
            "جدة",
        )
        self.assertEqual(
            order_count["data"]["details"]["المدينة"],
            "الرياض",
        )
        self.assertEqual(
            order_count["data"]["details"]["عدد الطلبات"],
            3,
        )

    def test_upload_city_question_skips_codex(self):
        client = TestClient(app, client=("127.0.0.1", 50000))

        with patch(
            "backend.app.routes.upload.LLMService"
        ) as llm_service:
            response = client.post(
                "/upload/ask",
                data={
                    "question": (
                        "أي مدينة حققت أعلى مبيعات؟"
                    )
                },
                files={
                    "file": (
                        "cities.xlsx",
                        city_workbook(),
                        (
                            "application/vnd.openxmlformats-officedocument."
                            "spreadsheetml.sheet"
                        ),
                    )
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["data"]["summary"],
            (
                "أفضل مدينة من حيث المبيعات هي جدة، "
                "بإجمالي مبيعات 2,520 ريال."
            ),
        )
        llm_service.assert_not_called()

    def test_reported_wording_routes_end_to_end_to_city_response(self):
        response = TestClient(app, client=("127.0.0.1", 50000)).post(
            "/upload/ask",
            data={
                "question": "ما هي أكثر مدينة من ناحية المبيعات؟"
            },
            files={
                "file": (
                    "cities.xlsx",
                    city_workbook(),
                    (
                        "application/vnd.openxmlformats-officedocument."
                        "spreadsheetml.sheet"
                    ),
                )
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["category"], "city")
        self.assertIn("جدة", data["summary"])
        self.assertIn("2,520 ريال", data["summary"])
        self.assertEqual(
            data["details"]["النسبة من مبيعات المتجر"],
            "36.84%",
        )
        self.assertEqual(len(data["recommendations"]), 1)
        self.assertNotIn("متوسط قيمة الطلب", data["details"])

    def test_all_natural_city_ranking_variations_use_city_agent(self):
        for question in self.CITY_RANKING_VARIATIONS:
            with self.subTest(question=question):
                route = BusinessQuestionRouter().route(question)
                self.assertEqual(route["intent"], "city_analysis")
                self.assertEqual(
                    QueryRouter().select_agent(question),
                    "CityAnalyticsAgent",
                )

                _, response = city_response(question)
                data = response["data"]
                self.assertEqual(data["category"], "city")
                self.assertIn("جدة", data["summary"])
                self.assertIn("2,520 ريال", data["summary"])
                self.assertEqual(
                    data["details"]["النسبة من مبيعات المتجر"],
                    "36.84%",
                )
                self.assertEqual(len(data["recommendations"]), 1)
                self.assertNotIn(
                    "متوسط قيمة الطلب",
                    data["details"],
                )


if __name__ == "__main__":
    unittest.main()
