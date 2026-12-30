from backend.app.agents.city_analytics_agent import (
    CityAnalyticsAgent,
)
from backend.app.agents.customer_analytics_agent import (
    CustomerAnalyticsAgent,
)
from backend.app.services.response_formatter import ResponseFormatter
from backend.app.services.business_formatter import BusinessFormatter


class BusinessResponseService:
    STATUS_ARABIC = {
        "Healthy": "صحي",
        "Moderate": "متوسط",
        "Needs Attention": "يحتاج إلى اهتمام",
        "Critical": "حرج",
    }

    def generate(
        self,
        question,
        route,
        analysis,
        orders,
        products,
    ):
        intent = route["intent"]
        metrics = analysis["metrics"]

        if intent == "unrelated":
            return self._message(
                "نطاق StorePilot AI",
                "general",
                (
                    "يمكنني حاليًا الإجابة فقط عن الأسئلة المتعلقة "
                    "ببيانات المتجر المرفوعة."
                ),
            )

        if intent in {
            "city_analysis",
            "city_ranking",
            "city_specific",
        }:
            internal = analysis["_internal"]
            result = CityAnalyticsAgent(
                orders,
                question,
                internal,
            ).analyze()

            return ResponseFormatter().format(
                {
                    "selected_agent": "CityAnalyticsAgent",
                    "result": result,
                }
            )

        if intent in {
            "customer_analysis",
            "customer_ranking",
            "customer_specific",
        }:
            return self._customer_response(question, metrics)

        if intent == "store_health":
            return self._health_response(analysis)

        if intent == "opportunities":
            count = route["requested_count"]
            return self._insight_response(
                title="فرص تحسين الأداء",
                category="opportunities",
                items=analysis["opportunities"],
                requested_count=count,
                empty_message=(
                    "لا تظهر فرص كافية قابلة للإثبات في البيانات "
                    "الحالية."
                ),
            )

        if intent == "risks":
            return self._insight_response(
                title="مخاطر المتجر",
                category="risks",
                items=analysis["risks"],
                requested_count=route["requested_count"],
                empty_message=(
                    "لا تظهر مخاطر تشغيلية جوهرية في البيانات الحالية."
                ),
            )

        if intent == "strengths":
            return self._insight_response(
                "نقاط القوة",
                "strengths",
                analysis["strengths"],
                route["requested_count"],
                "لا توجد نقاط قوة كافية لإثباتها من البيانات الحالية.",
            )

        if intent == "weaknesses":
            return self._insight_response(
                "نقاط الضعف",
                "weaknesses",
                analysis["weaknesses"],
                route["requested_count"],
                "لا تظهر نقاط ضعف جوهرية في البيانات الحالية.",
            )

        if intent in {
            "management_decision",
            "priority_action",
        }:
            return self._management_response(analysis)

        if intent == "kpi_analysis":
            return self._kpi_response(analysis)

        if intent == "trend_analysis":
            return self._trend_response(metrics)

        if intent in {
            "delayed_orders",
            "pending_orders",
            "cancelled_orders",
            "returned_orders",
            "status_analysis",
            "order_analysis",
        }:
            return self._orders_response(intent, metrics)

        if intent == "sales_analysis":
            return self._sales_response(metrics)

        if intent == "completion_rate":
            return self._completion_response(metrics)

        if intent in {
            "recommendations",
            "executive_report",
            "store_summary",
            "store_health",
            "performance_analysis",
            "comparison",
        }:
            return self._summary_response(analysis, intent)

        return self._summary_response(analysis, "store_summary")

    def _customer_response(self, question, metrics):
        result = CustomerAnalyticsAgent(
            question,
            metrics,
        ).analyze()
        query_type = result["query_type"]

        if query_type == "no_customer_data":
            return self._message(
                "تحليل العملاء",
                "customer",
                "لا تتوفر بيانات عملاء قابلة للتحليل.",
            )

        if query_type == "specific_customer":
            customer = result["requested_customer"]
            percentage = self._percentage(
                customer["total_sales"],
                result["total_sales"],
            )
            summary = (
                f"إجمالي مبيعات العميل {customer['customer']} هو "
                f"{self._currency(customer['total_sales'])} عبر "
                f"{BusinessFormatter.count('order', customer['order_count'])}، ويمثل "
                f"{BusinessFormatter.percentage(percentage)} من مبيعات المتجر."
            )
            details = {"العميل": customer}
        elif query_type == "ranking":
            summary = "ترتيب العملاء حسب إجمالي المبيعات."
            details = {
                "ترتيب العملاء": result[
                    "customer_sales_breakdown"
                ]
            }
        elif query_type == "top_orders":
            customer = result["top_customer_by_orders"]
            summary = (
                f"أكثر عميل طلبًا هو {customer['customer']} بعدد "
                f"{BusinessFormatter.count('order', customer['order_count'])}."
            )
            details = {
                "العميل": customer["customer"],
                "عدد الطلبات": customer["order_count"],
                "إجمالي المبيعات": self._currency(
                    customer["total_sales"]
                ),
            }
        else:
            customer = result["top_customer_by_sales"]
            percentage = self._percentage(
                customer["total_sales"],
                result["total_sales"],
            )
            summary = (
                f"أعلى عميل من حيث المبيعات هو "
                f"{customer['customer']} بإجمالي "
                f"{self._currency(customer['total_sales'])} عبر "
                f"{BusinessFormatter.count('order', customer['order_count'])}، ويمثل "
                f"{BusinessFormatter.percentage(percentage)} من مبيعات المتجر."
            )
            details = {
                "العميل": customer["customer"],
                "إجمالي المبيعات": self._currency(
                    customer["total_sales"]
                ),
                "عدد الطلبات": customer["order_count"],
                "النسبة من المبيعات": BusinessFormatter.percentage(
                    percentage
                ),
            }

        return self._message(
            "تحليل العملاء",
            "customer",
            summary,
            details,
        )

    def _health_response(self, analysis):
        health = analysis["health"]
        status = self.STATUS_ARABIC[
            health["health_status"]
        ]
        metrics = analysis["metrics"]
        confidence = {
            "Low": "منخفض",
            "Medium": "متوسط",
            "High": "مرتفع",
        }.get(health["confidence"], health["confidence"])
        conclusion = (
            f"أداء المتجر {status}"
            + (
                "، لكنه لا يواجه حالة حرجة حاليًا"
                if health["health_status"] == "Needs Attention"
                else ""
            )
        )
        reason_parts = [
            "تأخر "
            f"{BusinessFormatter.percentage(metrics['delayed_order_percentage'])} "
            "من الطلبات"
        ]
        if metrics["open_orders"]:
            reason_parts.append(
                "وجود "
                f"{BusinessFormatter.count('order', metrics['open_orders'])} "
                + (
                    "مفتوح"
                    if metrics["open_orders"] == 1
                    else "مفتوحين"
                    if metrics["open_orders"] == 2
                    else "مفتوحة"
                )
            )
        positive = health["positive_indicators"]
        positive_text = (
            f" ومن الجوانب الإيجابية: {positive[0]}"
            if positive
            else (
                " ولا توجد بيانات كافية لتحديد نقطة قوة مؤكدة"
            )
        )
        summary = (
            f"{conclusion}. بلغت درجة الصحة "
            f"{BusinessFormatter.number(health['health_score'])} من 100 "
            f"بمستوى ثقة {confidence}، ويرجع ذلك أساسًا إلى "
            f"{' و'.join(reason_parts)}.{positive_text}."
        )

        return self._message(
            "صحة المتجر",
            "health",
            summary,
            {
                "الأسباب": health["reasons"],
                "المؤشرات الإيجابية": health[
                    "positive_indicators"
                ],
                "المؤشرات السلبية": health[
                    "negative_indicators"
                ],
                "الأولويات": health["top_priorities"],
            },
        )

    def _insight_response(
        self,
        title,
        category,
        items,
        requested_count,
        empty_message,
    ):
        selected = (
            items[:requested_count]
            if requested_count is not None
            else items[:3]
        )

        if not selected:
            return self._message(
                title,
                category,
                empty_message,
            )

        if category == "opportunities":
            count_text = {
                1: "فرصة واحدة",
                2: "فرصتين",
            }.get(len(selected), f"{len(selected)} فرص")
        else:
            count_text = {
                1: "نتيجة واحدة",
                2: "نتيجتين",
            }.get(len(selected), f"{len(selected)} نتائج")
        summary = f"أهم {count_text} مدعومة بالبيانات."
        details = {
            str(index): {
                "العنوان": item["title"],
                "الملاحظة": item["observation"],
                "الدليل من البيانات": item[
                    "supporting_metric"
                ],
                "الأثر المتوقع": item["business_impact"],
                "الإجراء المقترح": item[
                    "recommended_action"
                ],
                "الأولوية": item["priority"],
            }
            for index, item in enumerate(selected, start=1)
        }

        return self._message(
            title,
            category,
            summary,
            details,
        )

    def _management_response(self, analysis):
        actions = analysis["priority_actions"]

        if not actions:
            return self._message(
                "القرار الإداري الأول",
                "management",
                "لا توجد أولوية موثوقة دون بيانات كافية.",
            )

        first = actions[0]
        next_actions = [
            item["recommended_action"]
            for item in actions[1:3]
        ]
        summary = f"القرار الأول: {first['title']}."

        return self._message(
            "القرار الإداري الأول",
            "management",
            summary,
            {
                "القرار الأول": first["title"],
                "سبب القرار": (
                    f"{first['observation']} "
                    f"{first['supporting_metric']}."
                ),
                "الإجراء الفوري": first[
                    "recommended_action"
                ],
                "الأثر المتوقع": first["business_impact"],
            },
            BusinessFormatter.deduplicate(
                next_actions,
                against=[first["recommended_action"]],
            ),
        )

    def _kpi_response(self, analysis):
        metrics = analysis["metrics"]
        risk = (
            analysis["risks"][0]
            if analysis["risks"]
            else None
        )

        if risk:
            summary = (
                f"أهم مؤشر يجب مراقبته هو: "
                f"{risk['supporting_metric']}."
            )
        else:
            summary = (
                "أهم مؤشر يجب مراقبته هو معدل إكمال الطلبات "
                "البالغ "
                f"{BusinessFormatter.percentage(metrics['completion_rate'])}."
            )

        return self._message(
            "مؤشرات الأداء",
            "kpi",
            summary,
            {
                "إجمالي المبيعات": self._currency(
                    metrics["total_sales"]
                ),
                "متوسط الطلب": self._currency(
                    metrics["average_order_value"]
                ),
                "معدل الإكمال": (
                    BusinessFormatter.percentage(
                        metrics["completion_rate"]
                    )
                ),
                "نسبة التأخير": (
                    BusinessFormatter.percentage(
                        metrics["delayed_order_percentage"]
                    )
                ),
            },
        )

    def _trend_response(self, metrics):
        if metrics["sales_trend"] is None:
            summary = (
                "لا تتوفر تواريخ صالحة كافية لتحليل الاتجاه."
            )
        else:
            labels = {
                "up": "صاعد",
                "down": "هابط",
                "stable": "مستقر",
            }
            summary = (
                f"اتجاه المبيعات {labels[metrics['sales_trend']]} "
                f"بين {metrics['first_order_date']} و"
                f"{metrics['last_order_date']}."
            )

        return self._message(
            "اتجاه الأداء",
            "trend",
            summary,
            {
                "المبيعات حسب التاريخ": metrics["sales_by_date"],
                "الطلبات حسب التاريخ": metrics["orders_by_date"],
            },
        )

    def _orders_response(self, intent, metrics):
        if intent == "delayed_orders":
            summary = (
                f"يوجد {metrics['delayed_orders']} طلبات متأخرة، "
                f"تمثل {metrics['delayed_order_percentage']}% من "
                "إجمالي الطلبات."
            )
        elif intent == "pending_orders":
            summary = (
                f"يوجد {metrics['pending_orders']} طلبات قيد "
                f"الانتظار، تمثل "
                f"{metrics['pending_order_percentage']}%."
            )
        elif intent == "cancelled_orders":
            count = metrics["cancelled_orders"]
            summary = (
                f"الطلبات الملغاة: {BusinessFormatter.count('order', count)}، "
                "وتمثل "
                f"{BusinessFormatter.percentage(metrics['cancelled_percentage'])} "
                "من إجمالي الطلبات."
            )
        elif intent == "returned_orders":
            count = metrics["returned_orders"]
            summary = (
                f"الطلبات المرتجعة والمستردة: "
                f"{BusinessFormatter.count('order', count)}، وتمثل "
                f"{BusinessFormatter.percentage(metrics['returned_percentage'])} "
                "من إجمالي الطلبات."
            )
        else:
            summary = (
                f"إجمالي الطلبات {metrics['total_orders']}؛ "
                f"المكتملة {metrics['completed_orders']}، "
                f"المتأخرة {metrics['delayed_orders']}، والمفتوحة "
                f"{metrics['open_orders']}."
            )

        details = {
            "الطلبات المتأخرة": metrics["delayed_orders"],
            "الطلبات قيد الانتظار": metrics["pending_orders"],
            "الطلبات قيد المعالجة": metrics["processing_orders"],
            "الطلبات المكتملة": metrics["completed_orders"],
        }

        if intent == "cancelled_orders":
            details["الطلبات الملغاة"] = metrics["cancelled_orders"]
        elif intent == "returned_orders":
            details["الطلبات المرتجعة"] = metrics["returned_orders"]

        return self._message("تحليل الطلبات", "orders", summary, details)

    def _sales_response(self, metrics):
        summary = (
            f"إجمالي المبيعات "
            f"{self._currency(metrics['total_sales'])}، ومتوسط قيمة "
            f"الطلب {self._currency(metrics['average_order_value'])}."
        )

        highest_order = metrics["highest_order"]
        details = {
            "إجمالي المبيعات": self._currency(
                metrics["total_sales"]
            ),
            "متوسط قيمة الطلب": self._currency(
                metrics["average_order_value"]
            ),
            "وسيط قيمة الطلب": self._currency(
                metrics["median_order_value"]
            ),
        }

        if highest_order:
            details["أعلى طلب"] = highest_order["customer"]

        return self._message(
            "تحليل المبيعات",
            "sales",
            summary,
            details,
        )

    def _completion_response(self, metrics):
        rate = BusinessFormatter.percentage(
            metrics["completion_rate"]
        )
        summary = (
            f"معدل إكمال الطلبات هو {rate}؛ إذ بلغ عدد الطلبات "
            f"المكتملة {metrics['completed_orders']} "
            f"من أصل {BusinessFormatter.count('order', metrics['total_orders'])}."
        )
        return self._message(
            "معدل إكمال الطلبات",
            "orders",
            summary,
            {
                "معدل الإكمال": rate,
                "الطلبات المكتملة": metrics["completed_orders"],
                "إجمالي الطلبات": metrics["total_orders"],
            },
        )

    def _summary_response(self, analysis, intent):
        metrics = analysis["metrics"]
        health = analysis["health"]
        status = self.STATUS_ARABIC[
            health["health_status"]
        ]
        summary = (
            f"أداء المتجر {status}: إجمالي المبيعات "
            f"{self._currency(metrics['total_sales'])} عبر "
            f"{BusinessFormatter.count('order', metrics['total_orders'])}، "
            "ومعدل الإكمال "
            f"{BusinessFormatter.percentage(metrics['completion_rate'])}."
        )
        top_risks = analysis["risks"][:3]
        top_opportunities = analysis["opportunities"][:3]

        return self._message(
            (
                "التقرير التنفيذي"
                if intent == "executive_report"
                else "ملخص أداء المتجر"
            ),
            "summary",
            summary,
            {
                "صحة المتجر": {
                    "الدرجة": (
                        f"{BusinessFormatter.number(health['health_score'])} "
                        "من 100"
                    ),
                    "معدل الإكمال": BusinessFormatter.percentage(
                        metrics["completion_rate"]
                    ),
                    "نسبة التأخير": BusinessFormatter.percentage(
                        metrics["delayed_order_percentage"]
                    ),
                },
                "أهم المخاطر": self._polished_insights(top_risks),
                "أهم الفرص": self._polished_insights(
                    top_opportunities
                ),
            },
        )

    @staticmethod
    def _message(
        title,
        category,
        summary,
        details=None,
        recommendations=None,
    ):
        return {
            "type": "message",
            "data": {
                "title": title,
                "category": category,
                "risk_level": None,
                "summary": summary,
                "details": details or {},
                "recommendations": recommendations or [],
            },
        }

    @staticmethod
    def _currency(value):
        return BusinessFormatter.currency(value)

    @staticmethod
    def _percentage(value, total):
        return round((value / total) * 100, 2) if total else 0

    @staticmethod
    def _polished_insights(items):
        return [
            {
                "العنوان": item["title"],
                "الدليل": item["supporting_metric"],
                "الإجراء": item["recommended_action"],
            }
            for item in items
        ]
