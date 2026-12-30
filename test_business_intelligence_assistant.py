import unittest

from backend.app.services.business_analysis_service import (
    BusinessAnalysisService,
)
from backend.app.services.business_response_service import (
    BusinessResponseService,
)
from backend.app.services.question_router_service import (
    BusinessQuestionRouter,
)


ORDERS = [
    {"id": 1, "customer": "Alpha", "status": "Delayed", "total": 850, "city": "Riyadh", "date": "2026-01-01"},
    {"id": 2, "customer": "Bravo", "status": "Shipped", "total": 420, "city": "Jeddah", "date": "2026-01-02"},
    {"id": 3, "customer": "Charlie", "status": "متأخر", "total": 1250, "city": "Dammam", "date": "2026-01-03"},
    {"id": 4, "customer": " alpha ", "status": "Pending", "total": 300, "city": "Riyadh", "date": "2026-01-04"},
    {"id": 5, "customer": "Delta", "status": "Delivered", "total": 990, "city": "Makkah", "date": "2026-01-05"},
    {"id": 6, "customer": "Echo", "status": "Completed", "total": 150, "city": "Abha", "date": "2026-01-06"},
    {"id": 7, "customer": "Foxtrot", "status": "Shipped", "total": 2100, "city": "Jeddah", "date": "2026-01-07"},
    {"id": 8, "customer": "Golf", "status": "Processing", "total": 780, "city": "Riyadh", "date": "2026-01-08"},
]


class BusinessIntelligenceAssistantTests(unittest.TestCase):
    def setUp(self):
        self.analysis = BusinessAnalysisService().analyze(ORDERS)
        self.router = BusinessQuestionRouter()
        self.responses = BusinessResponseService()

    def answer(self, question):
        route = self.router.route(question)
        return self.responses.generate(
            question,
            route,
            self.analysis,
            ORDERS,
            [],
        )

    def test_computes_acceptance_metrics_from_one_source(self):
        metrics = self.analysis["metrics"]

        self.assertEqual(metrics["total_orders"], 8)
        self.assertEqual(metrics["total_sales"], 6840)
        self.assertEqual(metrics["average_order_value"], 855)
        self.assertEqual(metrics["median_order_value"], 815)
        self.assertEqual(metrics["delayed_orders"], 2)
        self.assertEqual(metrics["delayed_order_percentage"], 25)
        self.assertEqual(metrics["pending_orders"], 1)
        self.assertEqual(metrics["processing_orders"], 1)
        self.assertEqual(metrics["completed_orders"], 4)
        self.assertEqual(metrics["completion_rate"], 50)
        self.assertEqual(metrics["open_orders"], 2)
        self.assertEqual(metrics["open_order_percentage"], 25)
        self.assertEqual(metrics["top_city_by_sales"]["city"], "Jeddah")
        self.assertEqual(metrics["top_city_sales"], 2520)
        self.assertEqual(metrics["top_city_by_orders"]["city"], "Riyadh")
        self.assertEqual(metrics["top_customer_by_sales"]["customer"], "Foxtrot")
        self.assertEqual(metrics["top_customer_by_orders"]["customer"], "Alpha")
        self.assertEqual(metrics["top_customer_order_count"], 2)

    def test_router_recognizes_arabic_english_and_scope(self):
        cases = {
            "هل المتجر صحي ولماذا؟": "store_health",
            "Give me three opportunities": "opportunities",
            "ما أكبر خطر؟": "risks",
            "قارن الأداء الحالي": "comparison",
            "ما أكثر حالة طلبات شيوعًا؟": "status_analysis",
            "من فاز بكأس العالم؟": "unrelated",
        }

        for question, intent in cases.items():
            with self.subTest(question=question):
                self.assertEqual(self.router.route(question)["intent"], intent)

        self.assertEqual(
            self.router.route("أعطني ثلاث فرص")["requested_count"],
            3,
        )

    def test_router_understands_arabic_digits_and_data_driven_cities(self):
        cases = {
            "أعطني ٣ فرص": 3,
            "أعطني ۱۰ فرص": 10,
            "أعطني فرصة واحدة": 1,
        }

        for question, count in cases.items():
            with self.subTest(question=question):
                self.assertEqual(
                    self.router.route(question)["requested_count"],
                    count,
                )

        self.assertEqual(
            self.router.route(
                "كم مبيعات القصيم؟",
                known_cities=["القصيم", "الرياض"],
            )["intent"],
            "city_specific",
        )
        self.assertEqual(
            self.router.route("حلل آخر ٧ أيام")["intent"],
            "trend_analysis",
        )

    def test_cancelled_and_refunded_orders_receive_specific_answers(self):
        orders = [
            {
                "id": 1,
                "customer": "Alpha",
                "status": "Cancelled",
                "total": 100,
                "city": "Riyadh",
            },
            {
                "id": 2,
                "customer": "Bravo",
                "status": "Refunded",
                "total": 200,
                "city": "Jeddah",
            },
        ]
        analysis = BusinessAnalysisService().analyze(orders)

        for question, expected_intent, expected_label in (
            ("كم الطلبات الملغية؟", "cancelled_orders", "الطلبات الملغاة"),
            ("كم الطلبات المرتجعة؟", "returned_orders", "الطلبات المرتجعة"),
        ):
            with self.subTest(question=question):
                route = self.router.route(question)
                response = self.responses.generate(
                    question,
                    route,
                    analysis,
                    orders,
                    [],
                )

                self.assertEqual(route["intent"], expected_intent)
                self.assertIn("طلب واحد", response["data"]["summary"])
                self.assertIn("50%", response["data"]["summary"])
                self.assertEqual(
                    response["data"]["details"][expected_label],
                    1,
                )

    def test_city_answers_use_only_city_metrics(self):
        top = self.answer("ما أفضل مدينة من حيث المبيعات؟")
        orders = self.answer("أي مدينة لديها أكبر عدد طلبات؟")
        specific = self.answer("كم مبيعات الرياض؟")

        self.assertIn("جدة", top["data"]["summary"])
        self.assertIn("2,520", top["data"]["summary"])
        self.assertIn("الرياض", orders["data"]["summary"])
        self.assertIn("3", orders["data"]["summary"])
        self.assertIn("1,930", specific["data"]["summary"])
        self.assertNotIn("Foxtrot", top["data"]["summary"])

    def test_customer_answers_include_sales_share_and_order_count(self):
        top = self.answer("من أعلى عميل من حيث المبيعات؟")
        frequent = self.answer("من أكثر عميل طلبًا؟")

        self.assertIn("Foxtrot", top["data"]["summary"])
        self.assertIn("2,100", top["data"]["summary"])
        self.assertIn("30.7%", top["data"]["summary"])
        self.assertIn("Alpha", frequent["data"]["summary"])
        self.assertIn("طلبين", frequent["data"]["summary"])

    def test_exact_opportunity_count_is_structured_and_grounded(self):
        response = self.answer("أعطني ثلاث فرص")

        self.assertEqual(len(response["data"]["details"]), 3)
        self.assertEqual(response["data"]["recommendations"], [])
        for item in response["data"]["details"].values():
            self.assertTrue(item["الدليل من البيانات"])
            self.assertTrue(item["الإجراء المقترح"])

    def test_health_management_kpi_and_risk_are_direct(self):
        health = self.answer("هل المتجر صحي ولماذا؟")
        management = self.answer("لو كنت مديرًا، ماذا تفعل أولًا؟")
        risk = self.answer("ما أكبر خطر؟")
        kpi = self.answer("ما أهم KPI يجب مراقبته؟")

        self.assertIn("درجة الصحة", health["data"]["summary"])
        self.assertEqual(
            set(management["data"]["details"]),
            {"القرار الأول", "سبب القرار", "الإجراء الفوري", "الأثر المتوقع"},
        )
        self.assertIn("25%", management["data"]["details"]["سبب القرار"])
        self.assertIn("25%", risk["data"]["details"]["1"]["الدليل من البيانات"])
        self.assertIn("25%", kpi["data"]["summary"])

    def test_unrelated_question_never_returns_store_analysis(self):
        response = self.answer("من فاز بكأس العالم؟")

        self.assertEqual(response["data"]["category"], "general")
        self.assertIn("فقط", response["data"]["summary"])
        self.assertNotIn("6,840", response["data"]["summary"])

    def test_empty_and_zero_sales_datasets_are_safe(self):
        for orders in (
            [],
            [{"id": 1, "customer": "", "status": "Delayed", "total": 0, "city": "", "date": ""}],
        ):
            with self.subTest(orders=orders):
                analysis = BusinessAnalysisService().analyze(orders)
                self.assertGreaterEqual(analysis["health"]["health_score"], 0)
                self.assertLessEqual(analysis["health"]["health_score"], 100)
                self.assertIsInstance(analysis["risks"], list)


if __name__ == "__main__":
    unittest.main()
