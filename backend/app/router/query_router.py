from backend.app.services.question_router_service import (
    BusinessQuestionRouter,
)


class QueryRouter:
    def select_agent(self, question: str) -> str:
        normalized_question = BusinessQuestionRouter.normalize(
            question
        )

        orders_keywords = [
            "order",
            "orders",
            "delay",
            "delayed",
            "طلب",
            "طلبات",
            "متأخر",
            "متأخرة",
            "تأخير",
            "شحنة",
            "شحن",
        ]

        sales_keywords = [
            "sale",
            "sales",
            "revenue",
            "income",
            "مبيعات",
            "المبيعات",
            "إيرادات",
            "الايرادات",
            "دخل",
            "ربح",
            "أرباح",
        ]

        inventory_keywords = [
            "inventory",
            "stock",
            "product",
            "products",
            "مخزون",
            "المخزون",
            "منتج",
            "منتجات",
            "نفاد",
            "ناقص",
            "منخفض",
            "توفير",
        ]

        full_analysis_keywords = [
            "analyze my store",
            "full analysis",
            "analyze everything",
            "حلل متجري",
            "حلل المتجر",
            "تحليل كامل",
            "حلل كل شيء",
            "وضع المتجر",
            "أداء المتجر",
        ]

        management_keywords = [
            "first decision",
            "first priority",
            "as a manager",
            "manager decision",
            "management priority",
            "لو كنت مدير",
            "كمدير",
            "مدير المتجر",
            "أول قرار",
            "القرار الأول",
            "وش أول قرار",
            "ما أول قرار",
            "الأولوية الأولى",
            "رتب الأولويات",
        ]

        city_keywords = [
            "city",
            "cities",
            "مدينه",
            "المدينه",
            "المدن",
            "الرياض",
            "جدة",
            "الدمام",
            "مكة",
            "أبها",
            "ابها",
            "riyadh",
            "jeddah",
            "dammam",
            "makkah",
            "mecca",
            "abha",
        ]

        store_context_keywords = [
            "my store",
            "store performance",
            "متجري",
            "المتجر",
        ]

        if any(
            keyword in normalized_question
            for keyword in management_keywords
        ):
            return "ManagementAgent"

        if any(
            keyword in normalized_question
            for keyword in city_keywords
        ):
            return "CityAnalyticsAgent"

        if any(
            keyword in normalized_question
            for keyword in full_analysis_keywords
        ):
            return "All"

        if any(
            keyword in normalized_question
            for keyword in orders_keywords
        ):
            return "OrdersAgent"

        if any(
            keyword in normalized_question
            for keyword in sales_keywords
        ):
            return "SalesAgent"

        if any(
            keyword in normalized_question
            for keyword in inventory_keywords
        ):
            return "InventoryAgent"

        if any(
            keyword in normalized_question
            for keyword in store_context_keywords
        ):
            return "All"

        return "Unsupported"
