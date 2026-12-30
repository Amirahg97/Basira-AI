from backend.app.services.business_formatter import BusinessFormatter


class BusinessRuleConfig:
    DELAYED_CRITICAL = 30
    DELAYED_HIGH = 20
    DELAYED_MEDIUM = 10
    OPEN_HIGH = 60
    OPEN_MEDIUM = 35
    CANCELLATION_HIGH = 20
    CANCELLATION_MEDIUM = 10
    CUSTOMER_CONCENTRATION_HIGH = 50
    CITY_CONCENTRATION_HIGH = 60
    HEALTHY_COMPLETION_RATE = 70
    SMALL_DATASET_SIZE = 5


class BusinessReasoningService:
    PRIORITY_ORDER = {
        "Critical": 4,
        "High": 3,
        "Medium": 2,
        "Low": 1,
    }

    def analyze(self, business_insights):
        metrics = business_insights["metrics"]
        risks = self._risks(metrics)
        opportunities = sorted(
            self._opportunities(metrics),
            key=lambda item: item["priority_score"],
            reverse=True,
        )
        strengths = self._strengths(metrics)
        weaknesses = self._weaknesses(metrics, risks)
        priority_actions = sorted(
            risks + opportunities,
            key=lambda item: self.PRIORITY_ORDER[
                item["priority"]
            ],
            reverse=True,
        )

        return {
            "risks": risks,
            "opportunities": opportunities,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "priority_actions": priority_actions,
            "recommendations": [
                {
                    "title": item["title"],
                    "supporting_metric": item[
                        "supporting_metric"
                    ],
                    "recommended_action": item[
                        "recommended_action"
                    ],
                    "priority": item["priority"],
                    "category": item["category"],
                }
                for item in priority_actions
            ],
        }

    def _risks(self, metrics):
        if metrics["total_orders"] == 0:
            return [
                self._insight(
                    title="عدم توفر بيانات طلبات",
                    observation=(
                        "لا توجد طلبات متاحة لبناء تحليل تشغيلي."
                    ),
                    supporting_metric="إجمالي الطلبات 0",
                    business_impact=(
                        "لا يمكن اتخاذ قرار موثوق دون بيانات."
                    ),
                    action=(
                        "رفع بيانات طلبات مكتملة ثم إعادة التحليل."
                    ),
                    priority="Critical",
                    category="data_quality",
                )
            ]

        risks = []
        delayed = metrics["delayed_order_percentage"]

        if delayed >= BusinessRuleConfig.DELAYED_CRITICAL:
            priority = "Critical"
        elif delayed >= BusinessRuleConfig.DELAYED_HIGH:
            priority = "High"
        elif delayed >= BusinessRuleConfig.DELAYED_MEDIUM:
            priority = "Medium"
        else:
            priority = None

        if priority:
            risks.append(
                self._insight(
                    title="ارتفاع الطلبات المتأخرة",
                    observation=(
                        f"يوجد {BusinessFormatter.count('order', metrics['delayed_orders'])} "
                        f"متأخر من أصل {BusinessFormatter.count('order', metrics['total_orders'])}."
                    ),
                    supporting_metric=(
                        "نسبة الطلبات المتأخرة "
                        f"{BusinessFormatter.percentage(delayed)}، "
                        "وقيمتها "
                        f"{BusinessFormatter.currency(metrics['delayed_sales_value'])}"
                    ),
                    business_impact=(
                        "قد ترتفع الشكاوى وتتأثر الإيرادات المرتبطة "
                        "بالطلبات المتأخرة."
                    ),
                    action=(
                        "مراجعة الطلبات المتأخرة والتواصل مع العملاء "
                        "وشركة الشحن اليوم."
                    ),
                    priority=priority,
                    category="fulfillment",
                )
            )

        open_percentage = metrics["open_order_percentage"]

        if open_percentage >= BusinessRuleConfig.OPEN_HIGH:
            priority = "High"
        elif open_percentage >= BusinessRuleConfig.OPEN_MEDIUM:
            priority = "Medium"
        else:
            priority = None

        if priority:
            risks.append(
                self._insight(
                    title="تراكم الطلبات المفتوحة",
                    observation=(
                        f"يوجد {metrics['open_orders']} طلبات معلقة "
                        "أو قيد المعالجة."
                    ),
                    supporting_metric=(
                        f"نسبة الطلبات المفتوحة {open_percentage}%"
                    ),
                    business_impact=(
                        "قد يتباطأ التحويل إلى الشحن وتتراكم الطلبات."
                    ),
                    action=(
                        "تحديد أسباب التعطل وتسريع انتقال الطلبات "
                        "الجاهزة إلى الشحن."
                    ),
                    priority=priority,
                    category="operations",
                )
            )

        if metrics["completed_orders"] == 0:
            risks.append(
                self._insight(
                    title="عدم وجود طلبات مكتملة",
                    observation=(
                        "لا توجد طلبات مشحونة أو مسلمة أو مكتملة."
                    ),
                    supporting_metric="عدد الطلبات المكتملة 0",
                    business_impact=(
                        "يشير ذلك إلى توقف دورة تنفيذ الطلبات."
                    ),
                    action=(
                        "مراجعة مسار التنفيذ وتحريك أول طلب جاهز "
                        "إلى حالة مكتملة."
                    ),
                    priority="Critical",
                    category="fulfillment",
                )
            )

        cancellation = metrics["cancellation_rate"]

        if cancellation >= BusinessRuleConfig.CANCELLATION_HIGH:
            priority = "High"
        elif cancellation >= BusinessRuleConfig.CANCELLATION_MEDIUM:
            priority = "Medium"
        else:
            priority = None

        if priority:
            risks.append(
                self._insight(
                    title="ارتفاع إلغاء الطلبات",
                    observation=(
                        f"تم إلغاء {metrics['cancelled_orders']} "
                        "طلبات."
                    ),
                    supporting_metric=(
                        f"معدل الإلغاء {cancellation}%"
                    ),
                    business_impact=(
                        "يؤدي الإلغاء إلى فقدان مبيعات محتملة."
                    ),
                    action=(
                        "تحليل أسباب الإلغاء ومعالجة السبب الأكثر "
                        "تكرارًا."
                    ),
                    priority=priority,
                    category="cancellation",
                )
            )

        concentration = metrics[
            "customer_sales_concentration_percentage"
        ]

        if (
            concentration
            >= BusinessRuleConfig.CUSTOMER_CONCENTRATION_HIGH
        ):
            customer = metrics["top_customer_by_sales"][
                "customer"
            ]
            risks.append(
                self._insight(
                    title="تركيز المبيعات لدى عميل واحد",
                    observation=(
                        f"العميل {customer} هو الأعلى مساهمة في "
                        "المبيعات."
                    ),
                    supporting_metric=(
                        f"يمثل {concentration}% من المبيعات"
                    ),
                    business_impact=(
                        "يعرض المتجر لتذبذب الإيرادات عند فقد العميل."
                    ),
                    action=(
                        "الحفاظ على العميل مع تنويع قاعدة العملاء "
                        "بشكل تدريجي."
                    ),
                    priority="High",
                    category="customer",
                )
            )

        city_concentration = metrics[
            "city_sales_concentration_percentage"
        ]

        if (
            city_concentration
            >= BusinessRuleConfig.CITY_CONCENTRATION_HIGH
        ):
            city = metrics["top_city_by_sales"]["city"]
            risks.append(
                self._insight(
                    title="تركيز جغرافي للمبيعات",
                    observation=(
                        f"المدينة {city} تستحوذ على الحصة الأكبر."
                    ),
                    supporting_metric=(
                        f"تمثل {city_concentration}% من المبيعات"
                    ),
                    business_impact=(
                        "يعتمد الأداء بدرجة مرتفعة على سوق جغرافي واحد."
                    ),
                    action=(
                        "اختبار نمو محدود في المدينة التالية ترتيبًا "
                        "مع الحفاظ على أداء المدينة المتصدرة."
                    ),
                    priority="Medium",
                    category="city",
                )
            )

        if (
            0 < metrics["total_orders"]
            < BusinessRuleConfig.SMALL_DATASET_SIZE
        ):
            risks.append(
                self._insight(
                    title="محدودية حجم البيانات",
                    observation=(
                        f"التحليل مبني على "
                        f"{metrics['total_orders']} طلبات فقط."
                    ),
                    supporting_metric=(
                        f"حجم العينة {metrics['total_orders']}"
                    ),
                    business_impact=(
                        "تنخفض الثقة في التعميم على أداء المتجر."
                    ),
                    action=(
                        "توسيع الفترة أو عدد الطلبات قبل اتخاذ قرارات "
                        "بعيدة المدى."
                    ),
                    priority="Low",
                    category="data_quality",
                )
            )

        return risks

    def _opportunities(self, metrics):
        if metrics["total_orders"] == 0:
            return []

        opportunities = []
        total_sales = metrics["total_sales"]

        if metrics["delayed_orders"] > 0:
            delayed_share = (
                metrics["delayed_sales_value"] / total_sales * 100
                if total_sales
                else 0
            )
            opportunities.append(
                self._opportunity(
                    title="تحسين سرعة تنفيذ الطلبات المتأخرة",
                    observation=(
                        f"توجد {BusinessFormatter.count('order', metrics['delayed_orders'])} "
                        "متأخرة تحتاج إلى معالجة."
                    ),
                    evidence=(
                        f"تمثل {BusinessFormatter.percentage(metrics['delayed_order_percentage'])} "
                        "من الطلبات، بقيمة "
                        f"{BusinessFormatter.currency(metrics['delayed_sales_value'])}"
                    ),
                    impact=(
                        "يحد خفض التأخير من تعرض الإيرادات والشكاوى."
                    ),
                    action=(
                        "تحديد أسباب التأخير ومعالجة الطلبات الأعلى "
                        "قيمة ثم تحديث العملاء."
                    ),
                    category="fulfillment",
                    scores=(90, min(100, delayed_share), 90, 90, 70, 100),
                )
            )

        if metrics["open_orders"] > 0:
            open_value = (
                metrics["pending_sales_value"]
                + metrics["processing_sales_value"]
            )
            revenue_share = (
                open_value / total_sales * 100 if total_sales else 0
            )
            opportunities.append(
                self._opportunity(
                    title="تسريع تحويل الطلبات المفتوحة",
                    observation=(
                        f"توجد {BusinessFormatter.count('order', metrics['open_orders'])} "
                        "معلقة أو قيد المعالجة."
                    ),
                    evidence=(
                        f"تمثل {BusinessFormatter.percentage(metrics['open_order_percentage'])} "
                        f"من الطلبات، بقيمة {BusinessFormatter.currency(open_value)}"
                    ),
                    impact=(
                        "تسريع التنفيذ يحول الطلبات الحالية إلى "
                        "مبيعات منفذة."
                    ),
                    action=(
                        "فرز الطلبات الجاهزة وتسريع تنفيذها حسب القيمة "
                        "والعمر."
                    ),
                    category="operations",
                    scores=(85, min(100, revenue_share), 70, 80, 75, 100),
                )
            )

        top_city = metrics["top_city_by_sales"]

        if top_city:
            contribution = metrics[
                "city_sales_concentration_percentage"
            ]
            opportunities.append(
                self._opportunity(
                    title="التوسع المدروس في المدينة الأعلى مبيعًا",
                    observation=(
                        f"حققت {top_city['city']} أعلى مبيعات بقيمة "
                        f"{BusinessFormatter.currency(top_city['total_sales'])}."
                    ),
                    evidence=(
                        "مساهمة المدينة "
                        f"{BusinessFormatter.percentage(contribution)} "
                        "من المبيعات"
                    ),
                    impact=(
                        "يمكن الاستفادة من الطلب المثبت لرفع المبيعات."
                    ),
                    action=(
                        "اختبار حملة محلية محدودة وقياس التحويل "
                        "وتكلفة اكتساب العميل."
                    ),
                    category="city",
                    scores=(35, 65, 50, 25, 50, 100),
                )
            )

        top_customer = metrics["top_customer_by_sales"]

        if top_customer:
            opportunities.append(
                self._opportunity(
                    title="تنمية العملاء ذوي القيمة العالية",
                    observation=(
                        f"حقق {top_customer['customer']} أعلى مساهمة "
                        f"بقيمة {BusinessFormatter.currency(top_customer['total_sales'])} "
                        f"عبر {BusinessFormatter.count('order', top_customer['order_count'])}."
                    ),
                    evidence=(
                        "مساهمة العميل "
                        f"{BusinessFormatter.percentage(metrics['top_customer_sales_percentage'])}"
                    ),
                    impact=(
                        "تحسين الاحتفاظ قد يحمي مبيعات مثبتة."
                    ),
                    action=(
                        "اختبار عرض احتفاظ أو تواصل شخصي ملائم "
                        "لسجل العميل."
                    ),
                    category="customer",
                    scores=(40, 70, 80, 45, 60, 100),
                )
            )

        if (
            metrics["average_order_value"]
            >= metrics["median_order_value"]
            and metrics["average_order_value"] > 0
        ):
            opportunities.append(
                self._opportunity(
                    title="البناء على قيمة الطلب",
                    observation=(
                        "متوسط الطلب "
                        f"{BusinessFormatter.currency(metrics['average_order_value'])} "
                        f"مقابل وسيط {BusinessFormatter.currency(metrics['median_order_value'])}."
                    ),
                    evidence=(
                        "متوسط قيمة الطلب "
                        f"{BusinessFormatter.currency(metrics['average_order_value'])}"
                    ),
                    impact=(
                        "يمكن رفع الإيراد عبر عروض مترابطة مدروسة."
                    ),
                    action=(
                        "اختبار حزم أو بيع تكميلي على المنتجات "
                        "المرتبطة بالطلبات الأعلى قيمة."
                    ),
                    category="sales",
                    scores=(25, 65, 40, 20, 50, 80),
                )
            )

        if metrics["repeat_customers"]:
            opportunities.append(
                self._opportunity(
                    title="تنمية العملاء المتكررين",
                    observation=(
                        f"يوجد {BusinessFormatter.count('customer', len(metrics['repeat_customers']))} "
                        "متكرر."
                    ),
                    evidence=(
                        f"نسبة العملاء المتكررين "
                        f"{BusinessFormatter.percentage(metrics['repeat_customer_percentage'])}"
                    ),
                    impact=(
                        "الاحتفاظ بالعملاء المتكررين قد يدعم إيرادًا "
                        "أكثر استقرارًا."
                    ),
                    action=(
                        "اختبار برنامج ولاء أو عرض مخصص للعملاء "
                        "المتكررين."
                    ),
                    category="customer",
                    scores=(35, 55, 75, 35, 55, 95),
                )
            )

        return opportunities

    @staticmethod
    def _number(value):
        number = float(value)
        return (
            str(int(number))
            if number.is_integer()
            else str(round(number, 2))
        )

    def _strengths(self, metrics):
        strengths = []

        if (
            metrics["completion_rate"]
            >= BusinessRuleConfig.HEALTHY_COMPLETION_RATE
        ):
            strengths.append(
                self._insight(
                    title="تنفيذ طلبات صحي",
                    observation=(
                        f"اكتمل {metrics['completed_orders']} من "
                        f"{metrics['total_orders']} طلبات."
                    ),
                    supporting_metric=(
                        f"معدل الإكمال {metrics['completion_rate']}%"
                    ),
                    business_impact=(
                        "يدعم رضا العملاء واستقرار التشغيل."
                    ),
                    action="الحفاظ على عملية التنفيذ الحالية ومراقبتها.",
                    priority="Low",
                    category="fulfillment",
                )
            )

        if (
            metrics["cancellation_rate"] == 0
            and metrics["total_orders"] >= 5
        ):
            strengths.append(
                self._insight(
                    title="انخفاض إلغاء الطلبات",
                    observation="لا توجد طلبات ملغاة في البيانات الحالية.",
                    supporting_metric="معدل الإلغاء 0%",
                    business_impact=(
                        "يحافظ ذلك على المبيعات المسجلة في العينة."
                    ),
                    action="مراقبة معدل الإلغاء والحفاظ على مستواه.",
                    priority="Low",
                    category="cancellation",
                )
            )

        return strengths

    @staticmethod
    def _weaknesses(metrics, risks):
        return [
            {
                **risk,
                "category": risk["category"],
            }
            for risk in risks
            if risk["priority"] in {"Critical", "High", "Medium"}
        ]

    @staticmethod
    def _insight(
        title,
        observation,
        supporting_metric,
        business_impact,
        action,
        priority,
        category,
    ):
        return {
            "title": title,
            "observation": observation,
            "supporting_metric": supporting_metric,
            "business_impact": business_impact,
            "recommended_action": action,
            "priority": priority,
            "category": category,
        }

    @classmethod
    def _opportunity(
        cls,
        title,
        observation,
        evidence,
        impact,
        action,
        category,
        scores,
    ):
        names = (
            "operational_impact",
            "revenue_impact",
            "customer_impact",
            "urgency",
            "ease_of_execution",
            "evidence_strength",
        )
        score_values = dict(zip(names, scores))
        priority_score = round(
            score_values["operational_impact"] * 0.25
            + score_values["revenue_impact"] * 0.25
            + score_values["customer_impact"] * 0.20
            + score_values["urgency"] * 0.15
            + score_values["ease_of_execution"] * 0.05
            + score_values["evidence_strength"] * 0.10,
            2,
        )
        priority = (
            "High" if priority_score >= 70
            else "Medium" if priority_score >= 50
            else "Low"
        )
        return {
            **cls._insight(
                title,
                observation,
                evidence,
                impact,
                action,
                priority,
                category,
            ),
            **score_values,
            "priority_score": priority_score,
        }
