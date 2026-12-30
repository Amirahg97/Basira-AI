import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.business_analysis_service import (
    BusinessAnalysisService,
)
from backend.app.services.business_formatter import BusinessFormatter
from backend.app.services.business_response_service import (
    BusinessResponseService,
)
from backend.app.services.question_router_service import (
    BusinessQuestionRouter,
)
from backend.app.services.status_definitions import OrderStatusGroups
from test_business_intelligence_assistant import ORDERS


class QualityPolishTests(unittest.TestCase):
    def setUp(self):
        self.analysis = BusinessAnalysisService().analyze(ORDERS)
        self.router = BusinessQuestionRouter()
        self.responses = BusinessResponseService()

    def answer(self, question):
        route = self.router.route(question)
        return self.responses.generate(
            question, route, self.analysis, ORDERS, []
        )

    def test_shared_completion_definitions_and_cross_service_value(self):
        metrics = self.analysis["metrics"]
        self.assertEqual(
            OrderStatusGroups.COMPLETED,
            {"Shipped", "Delivered", "Completed"},
        )
        self.assertEqual(metrics["delivered_rate"], 12.5)
        self.assertEqual(metrics["fulfillment_rate"], 37.5)
        self.assertEqual(metrics["completed_orders"], 4)
        self.assertEqual(metrics["completion_rate"], 50)
        self.assertIn(
            "50%",
            self.analysis["health"]["reasons"][0],
        )
        self.assertIn(
            "50%",
            self.answer("كم معدل إكمال الطلبات؟")["data"]["summary"],
        )

        with patch(
            "backend.app.routes.dashboard.DataService.load_orders",
            return_value=ORDERS,
        ):
            dashboard = TestClient(app).get(
                "/dashboard/summary"
            ).json()
        self.assertEqual(dashboard["completion_rate"], 50)

    def test_opportunity_formula_and_operational_priority(self):
        opportunities = self.analysis["opportunities"]
        first = opportunities[0]
        expected = round(
            first["operational_impact"] * 0.25
            + first["revenue_impact"] * 0.25
            + first["customer_impact"] * 0.20
            + first["urgency"] * 0.15
            + first["ease_of_execution"] * 0.05
            + first["evidence_strength"] * 0.10,
            2,
        )
        self.assertEqual(first["priority_score"], expected)
        self.assertEqual(
            first["title"],
            "تحسين سرعة تنفيذ الطلبات المتأخرة",
        )
        self.assertIn(
            first,
            opportunities[:3],
        )

    def test_shared_formatting_pluralization_and_deduplication(self):
        self.assertEqual(BusinessFormatter.currency(6840.0), "6,840 ريال")
        self.assertEqual(BusinessFormatter.percentage(30.70), "30.7%")
        self.assertEqual(BusinessFormatter.number(18.75), "18.75")
        self.assertEqual(
            BusinessFormatter.count("order", 1), "طلب واحد"
        )
        self.assertEqual(
            BusinessFormatter.count("order", 2), "طلبين"
        )
        action = (
            "مراجعة الطلبات المتأخرة والتواصل مع العملاء "
            "وشركة الشحن اليوم."
        )
        self.assertEqual(
            BusinessFormatter.deduplicate(
                [action, f"  {action}  "]
            ),
            [action],
        )

    def test_no_unsupported_positive_claim_for_small_sample(self):
        analysis = BusinessAnalysisService().analyze(
            [
                {
                    "id": 1,
                    "customer": "A",
                    "status": "Pending",
                    "total": 815,
                    "city": "Riyadh",
                }
            ]
        )
        self.assertEqual(analysis["strengths"], [])
        response = BusinessResponseService().generate(
            "هل أداء المتجر صحي؟",
            {"intent": "store_health", "requested_count": None},
            analysis,
            [],
            [],
        )
        self.assertIn(
            "لا توجد بيانات كافية لتحديد نقطة قوة مؤكدة",
            response["data"]["summary"],
        )

    def test_executive_health_and_intent_specific_sections(self):
        health = self.answer("هل أداء المتجر صحي؟ ولماذا؟")
        opportunities = self.answer(
            "اذكر أهم ثلاث فرص لتحسين الأداء."
        )

        self.assertTrue(
            health["data"]["summary"].startswith("أداء المتجر")
        )
        self.assertIn("درجة الصحة", health["data"]["summary"])
        self.assertIn("مستوى ثقة", health["data"]["summary"])
        self.assertEqual(
            set(health["data"]["details"]),
            {
                "الأسباب",
                "المؤشرات الإيجابية",
                "المؤشرات السلبية",
                "الأولويات",
            },
        )
        self.assertEqual(len(opportunities["data"]["details"]), 3)
        self.assertEqual(opportunities["data"]["recommendations"], [])

    def test_all_acceptance_questions_return_relevant_messages(self):
        questions = [
            "لخص أداء المتجر.",
            "هل أداء المتجر صحي؟ ولماذا؟",
            "اذكر أهم ثلاث فرص لتحسين الأداء.",
            "ما أكبر خطر في المتجر؟",
            "لو كنت مدير المتجر، ماذا ستفعل أولًا؟",
            "ما أفضل مدينة من حيث المبيعات؟",
            "كم مبيعات الرياض؟",
            "من أعلى عميل من حيث المبيعات؟",
            "من أكثر عميل طلبًا؟",
            "كم معدل إكمال الطلبات؟",
        ]
        for question in questions:
            with self.subTest(question=question):
                response = self.answer(question)
                self.assertEqual(response["type"], "message")
                self.assertIsInstance(
                    response["data"]["summary"], str
                )
                self.assertTrue(response["data"]["summary"])


if __name__ == "__main__":
    unittest.main()
