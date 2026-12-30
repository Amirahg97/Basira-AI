import re

from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)


class CityAnalyticsAgent:
    CITY_DISPLAY_NAMES = {
        "riyadh": "الرياض",
        "jeddah": "جدة",
        "dammam": "الدمام",
        "makkah": "مكة",
        "mecca": "مكة",
        "abha": "أبها",
        "الرياض": "الرياض",
        "جدة": "جدة",
        "الدمام": "الدمام",
        "دمام": "الدمام",
        "مكة": "مكة",
        "أبها": "أبها",
        "ابها": "أبها",
    }

    def __init__(
        self,
        orders,
        question,
        business_insights=None,
    ):
        self.orders = orders
        self.question = question
        self.business_insights = (
            business_insights
            or BusinessInsightsEngine().analyze(orders)
        )

    def analyze(self):
        metrics = self.business_insights["metrics"]
        breakdown = metrics["city_sales_breakdown"]

        if not breakdown:
            return {
                "agent": "CityAnalyticsAgent",
                "query_type": "no_city_data",
                "top_city_by_sales": None,
                "top_city_sales": 0,
                "city_sales_breakdown": [],
            }

        requested_city = self._requested_city(breakdown)
        normalized_question = self._normalize(self.question)
        top_city_by_order_count = max(
            breakdown,
            key=lambda item: (
                item["order_count"],
                item["total_sales"],
            ),
        )

        if requested_city is not None:
            return {
                "agent": "CityAnalyticsAgent",
                "query_type": "specific_city",
                "requested_city": requested_city,
                "top_city_by_sales": metrics[
                    "top_city_by_sales"
                ]["city"],
                "top_city_sales": metrics["top_city_sales"],
                "total_sales": metrics["total_sales"],
                "top_city_by_order_count": (
                    top_city_by_order_count
                ),
                "city_sales_breakdown": breakdown,
            }

        if "رتب" in normalized_question or "ترتيب" in normalized_question:
            query_type = "ranking"
        elif (
            "عدد طلبات" in normalized_question
            or "عدد الطلبات" in normalized_question
            or "اكبر عدد" in normalized_question
            or "أكبر عدد" in self.question
        ):
            query_type = "top_order_count"
        else:
            query_type = "top_sales"

        return {
            "agent": "CityAnalyticsAgent",
            "query_type": query_type,
            "top_city_by_sales": metrics[
                "top_city_by_sales"
            ]["city"],
            "top_city_sales": metrics["top_city_sales"],
            "total_sales": metrics["total_sales"],
            "top_city_by_order_count": top_city_by_order_count,
            "city_sales_breakdown": breakdown,
        }

    def _requested_city(self, breakdown):
        normalized_question = self._normalize(self.question)

        for city_result in breakdown:
            city = city_result["city"]
            city_normalized = self._normalize(city)
            display_name = self._display_city(city)

            if (
                city_normalized in normalized_question
                or self._normalize(display_name)
                in normalized_question
            ):
                return city_result

        return None

    @classmethod
    def _display_city(cls, city):
        normalized = cls._normalize(city)

        return cls.CITY_DISPLAY_NAMES.get(
            normalized,
            str(city).strip(),
        )

    @staticmethod
    def _normalize(value):
        normalized = str(value).strip().casefold()
        normalized = (
            normalized
            .replace("أ", "ا")
            .replace("إ", "ا")
            .replace("آ", "ا")
        )

        return re.sub(r"\s+", " ", normalized)
