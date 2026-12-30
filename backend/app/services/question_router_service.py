import re


class BusinessQuestionRouter:
    CITY_RANKING_PATTERNS = [
        "top مدينه",
        "مدينه top",
        "top المدن",
        "المدينه top",
        "اي مدينه حققت top مبيعات",
        "مدينه باعت",
        "المدينه الاولي بالمبيعات",
        "top city",
        "city with top sales",
        "city generated top sales",
        "city generated top revenue",
        "city generated the top",
        "highest selling city",
        "highest revenue city",
        "best performing city",
        "leading city by sales",
        "leading city by revenue",
        "which city has top sales",
        "which city has the top",
        "which city sold the most",
        "which city sold the top",
    ]
    UNRELATED_PATTERNS = [
        "كأس العالم",
        "كاس العالم",
        "عاصمة",
        "اكتب قصيدة",
        "الطقس",
        "world cup",
        "capital of",
        "write a poem",
        "weather",
    ]

    def route(self, question, known_cities=None):
        text = self.normalize(question)
        requested_count = self._requested_count(text)

        if self._contains(text, self.UNRELATED_PATTERNS):
            intent = "unrelated"
        elif self._contains(text, self.CITY_RANKING_PATTERNS):
            intent = "city_analysis"
        elif self._contains(
            text,
            [
                "لو كنت مدير",
                "كمدير",
                "اول قرار",
                "ماذا ستفعل اولا",
                "وش اول قرار",
                "what should i do first",
                "first decision",
                "priority action",
            ],
        ):
            intent = "management_decision"
        elif self._contains(
            text,
            [
                "صحي",
                "صحة المتجر",
                "store healthy",
                "store health",
                "healthy and why",
            ],
        ):
            intent = "store_health"
        elif self._contains(
            text,
            [
                "فرص",
                "فرصة",
                "opportunities",
                "opportunity",
            ],
        ):
            intent = "opportunities"
        elif self._contains(
            text,
            [
                "مخاطر",
                "خطر",
                "اكبر مشكلة",
                "أكبر مشكلة",
                "اكبر خطر",
                "أكبر خطر",
                "biggest risk",
                "business risk",
                "risks",
            ],
        ):
            intent = "risks"
        elif self._contains(
            text,
            [
                "القوة والضعف",
                "نقاط القوة والضعف",
                "strengths and weaknesses",
            ],
        ):
            intent = "performance_analysis"
        elif self._contains(
            text,
            ["نقاط القوة", "القوة", "strengths", "strength"],
        ):
            intent = "strengths"
        elif self._contains(
            text,
            ["نقاط الضعف", "الضعف", "weaknesses", "weakness"],
        ):
            intent = "weaknesses"
        elif self._contains(
            text,
            [
                "تقرير تنفيذي",
                "executive report",
            ],
        ):
            intent = "executive_report"
        elif self._contains(
            text,
            [
                "مؤشر",
                "مؤشرات",
                "kpi",
                "kpis",
            ],
        ):
            intent = "kpi_analysis"
        elif self._contains(
            text,
            [
                "رتب المدن",
                "ترتيب المدن",
                "rank cities",
            ],
        ):
            intent = "city_ranking"
        elif self._contains(
            text,
            [
                "مدينه",
                "المدن",
                "الرياض",
                "جدة",
                "الدمام",
                "مكة",
                "ابها",
                "city",
                "cities",
                "riyadh",
                "jeddah",
                "dammam",
                "makkah",
                "abha",
            ],
        ) or self._mentions_known_city(text, known_cities):
            intent = "city_specific"
        elif self._contains(
            text,
            [
                "رتب العملاء",
                "ترتيب العملاء",
                "rank customers",
            ],
        ):
            intent = "customer_ranking"
        elif self._contains(
            text,
            [
                "عميل",
                "العملاء",
                "customer",
                "customers",
            ],
        ):
            intent = "customer_analysis"
        elif self._contains(
            text,
            ["متاخر", "تاخير", "delayed", "late orders"],
        ):
            intent = "delayed_orders"
        elif self._contains(
            text,
            ["قيد الانتظار", "معلقة", "pending"],
        ):
            intent = "pending_orders"
        elif self._contains(
            text,
            [
                "ملغي",
                "ملغيه",
                "الغاء الطلب",
                "الطلبات الملغاه",
                "cancelled order",
                "canceled order",
                "cancellation",
            ],
        ):
            intent = "cancelled_orders"
        elif self._contains(
            text,
            [
                "مرتجع",
                "مرتجعه",
                "مسترجع",
                "استرجاع الطلب",
                "returned order",
                "refunded order",
                "refund",
                "returns",
            ],
        ):
            intent = "returned_orders"
        elif self._contains(
            text,
            [
                "معدل اكمال",
                "نسبة الاكمال",
                "completion rate",
            ],
        ):
            intent = "completion_rate"
        elif self._contains(
            text,
            [
                "حالة الطلب",
                "حالات الطلب",
                "حالة طلبات",
                "اكثر حالة",
                "حاله الطلب",
                "حالات الطلب",
                "حاله طلبات",
                "top حاله",
                "status analysis",
                "most common status",
            ],
        ):
            intent = "status_analysis"
        elif self._contains(
            text,
            [
                "مخزون",
                "المخزون",
                "منتج",
                "inventory",
                "stock",
                "product",
            ],
        ):
            intent = "inventory_analysis"
        elif self._contains(
            text,
            [
                "توصيات",
                "تحسين",
                "recommendations",
                "improve",
            ],
        ):
            intent = "recommendations"
        elif self._contains(
            text,
            [
                "قارن",
                "مقارنة",
                "compare",
                "comparison",
            ],
        ):
            intent = "comparison"
        elif self._contains(
            text,
            [
                "اتجاه",
                "تطور",
                "اخر ايام",
                "اخر يوم",
                "خلال الايام",
                "last days",
                "last week",
                "trend",
            ],
        ) or re.search(
            r"\b(?:اخر|خلال|last|past)\s+(?:\d+\s+)?"
            r"(?:يوم|ايام|اسبوع|اسابيع|day|days|week|weeks)\b",
            text,
        ):
            intent = "trend_analysis"
        elif self._contains(
            text,
            [
                "مبيعات",
                "ايرادات",
                "متوسط قيمة",
                "sales",
                "revenue",
                "average order",
            ],
        ):
            intent = "sales_analysis"
        elif self._contains(
            text,
            [
                "طلبات",
                "طلب",
                "orders",
                "order analysis",
            ],
        ):
            intent = "order_analysis"
        elif self._contains(
            text,
            [
                "لخص",
                "ملخص",
                "اداء",
                "المتجر",
                "متجري",
                "summarize",
                "performance",
                "store",
            ],
        ):
            intent = "store_summary"
        else:
            intent = "unrelated"

        return {
            "intent": intent,
            "requested_count": requested_count,
        }

    @staticmethod
    def _contains(text, patterns):
        return any(
            BusinessQuestionRouter.normalize(pattern) in text
            for pattern in patterns
        )

    @staticmethod
    def normalize(value):
        text = str(value).strip().casefold()
        text = text.translate(
            str.maketrans(
                "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹",
                "01234567890123456789",
            )
        )
        text = (
            text.replace("أ", "ا")
            .replace("إ", "ا")
            .replace("آ", "ا")
            .replace("ى", "ي")
            .replace("ة", "ه")
            .replace("ـ", "")
        )
        text = re.sub(
            r"[\u064b-\u065f\u0670؟?!،,.;:]+",
            " ",
            text,
        )
        text = re.sub(r"\bمن ناحي[هة]\b", "من حيث", text)
        text = re.sub(
            r"\b(?:الاعلي|اعلي|الاكثر|اكثر|افضل|الاولي)\b",
            "top",
            text,
        )
        text = re.sub(
            r"\b(?:highest|most|best)(?:-performing|-selling)?\b",
            "top",
            text,
        )
        return re.sub(r"\s+", " ", text).strip()

    _normalize = normalize

    @staticmethod
    def _mentions_known_city(text, known_cities):
        for city in known_cities or ():
            normalized_city = BusinessQuestionRouter.normalize(city)

            if len(normalized_city) < 2:
                continue

            if re.search(
                r"(?<!\w)" + re.escape(normalized_city) + r"(?!\w)",
                text,
            ):
                return True

        return False

    @staticmethod
    def _requested_count(text):
        digit_match = re.search(r"(?<!\d)(10|[1-9])(?!\d)", text)

        if digit_match:
            return int(digit_match.group(1))

        words = {
            "واحدة": 1,
            "واحد": 1,
            "فرصتين": 2,
            "اثنتين": 2,
            "اثنين": 2,
            "ثلاث": 3,
            "ثلاثة": 3,
            "اربع": 4,
            "اربعة": 4,
            "خمس": 5,
            "خمسة": 5,
            "one": 1,
            "two": 2,
            "three": 3,
            "four": 4,
            "five": 5,
        }

        for word, count in words.items():
            if BusinessQuestionRouter.normalize(word) in text:
                return count

        return None
