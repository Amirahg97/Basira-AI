from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)
from backend.app.agents.city_analytics_agent import (
    CityAnalyticsAgent,
)


class ResponseFormatter:
    def format(self, result: dict) -> dict:
        selected_agent = result.get("selected_agent")

        if selected_agent == "Unsupported":
            return {
                "type": "message",
                "data": {
                    "title": "نطاق StorePilot AI",
                    "category": "general",
                    "risk_level": None,
                    "summary": (
                        "يمكنني حاليًا الإجابة فقط عن الأسئلة المتعلقة "
                        "ببيانات المتجر المرفوعة."
                    ),
                    "details": {},
                    "recommendations": [],
                },
            }

        if selected_agent == "ManagementAgent":
            decision = result["result"]
            immediate_action = decision["immediate_action"]
            executive_summaries = {
                "orders": (
                    "الأولوية الإدارية الآن هي معالجة الطلب المتأخر "
                    "وحماية تجربة العميل."
                ),
                "customer_risk": (
                    "الأولوية الإدارية الآن هي معالجة مشكلة الطلب "
                    "المرتبطة بالعميل."
                ),
                "inventory": (
                    "الأولوية الإدارية الآن هي تقليل خطر نفاد المنتج "
                    "الأكثر احتياجًا لإعادة التوفير."
                ),
                "sales": (
                    "الأولوية الإدارية الآن هي استثمار فرصة تحسين "
                    "المبيعات."
                ),
                "data": (
                    "الأولوية الإدارية الآن هي استكمال البيانات اللازمة "
                    "لاتخاذ قرار موثوق."
                ),
                "optimization": (
                    "الأولوية الإدارية الآن هي الحفاظ على الاستقرار "
                    "ومراجعة فرص التحسين."
                ),
            }
            executive_summary = executive_summaries[
                decision["priority"]
            ]

            return {
                "type": "message",
                "data": {
                    "title": "القرار الإداري الأول",
                    "category": "management",
                    "risk_level": (
                        "مرتفع"
                        if decision["risk_level"] == "High"
                        else "منخفض"
                    ),
                    "summary": executive_summary,
                    "details": {
                        "القرار الأول": decision["decision"],
                        "سبب القرار": decision["reason"],
                        "الإجراء الفوري": immediate_action,
                        "الأثر المتوقع": (
                            decision["expected_impact"]
                        ),
                    },
                    "recommendations": decision[
                        "secondary_priorities"
                    ],
                },
            }

        if selected_agent == "CityAnalyticsAgent":
            city_result = result["result"]

            return self._format_city_analytics(city_result)

        if selected_agent == "SalesAgent":
            sales = result["result"]
            highest_order = sales["highest_order"]

            return {
                "type": "message",
                "data": {
                    "title": "تحليل المبيعات",
                    "category": "sales",
                    "risk_level": None,
                    "summary": (
                        f"إجمالي المبيعات هو {sales['total_sales']} ريال، "
                        f"ومتوسط قيمة الطلب {sales['average_order_value']} ريال."
                    ),
                    "details": {
                        "إجمالي المبيعات": f"{sales['total_sales']} ريال",
                        "متوسط قيمة الطلب": (
                            f"{sales['average_order_value']} ريال"
                        ),
                        "أعلى طلب": (
                            highest_order["customer"]
                            if highest_order
                            else "لا توجد بيانات"
                        ),
                    },
                    "recommendations": [
                        (
                            "ننصح بزيادة الحملات التسويقية لتحسين المبيعات."
                            if sales["total_sales"] < 5000
                            else "أداء المبيعات ممتاز؛ حافظ على النهج الحالي."
                        )
                    ],
                },
            }

        if selected_agent == "OrdersAgent":
            orders = result["result"]

            return {
                "type": "message",
                "data": {
                    "title": "تحليل الطلبات",
                    "category": "orders",
                    "risk_level": (
                        "مرتفع"
                        if orders["risk_level"] == "High"
                        else "منخفض"
                    ),
                    "summary": orders["summary"],
                    "details": {},
                    "recommendations": orders["recommendations"],
                },
            }

        if selected_agent == "InventoryAgent":
            inventory = result["result"]

            low_stock_products = [
                {
                    "المنتج": product["name"],
                    "الكمية المتبقية": product["stock"],
                    "الكمية المباعة": product["sold"],
                }
                for product in inventory["low_stock_products"]
            ]

            best_seller = inventory["best_selling_product"]
            best_seller_details = (
                {
                    "المنتج": best_seller["name"],
                    "الكمية المتبقية": best_seller["stock"],
                    "الكمية المباعة": best_seller["sold"],
                }
                if best_seller
                else {}
            )

            return {
                "type": "message",
                "data": {
                    "title": "تحليل المخزون",
                    "category": "inventory",
                    "risk_level": (
                        "مرتفع"
                        if inventory["risk_level"] == "High"
                        else "منخفض"
                    ),
                    "summary": inventory["summary"],
                    "details": {
                        "المنتجات منخفضة المخزون": low_stock_products,
                        "المنتج الأكثر مبيعًا": best_seller_details,
                    },
                    "recommendations": inventory["recommendations"],
                },
            }

        if result.get("store_status") == "Analyzed":
            orders = result["results"]["orders"]
            sales = result["results"]["sales"]
            inventory = result["results"]["inventory"]
            highest_order = sales["highest_order"]
            best_seller = inventory["best_selling_product"]
            business_insights = result.get("business_insights") or {}
            metrics = business_insights.get("metrics", {})
            low_stock_products = inventory.get(
                "low_stock_products",
                [],
            )
            out_of_stock_products = inventory.get(
                "out_of_stock_products",
                [],
            )
            has_inventory_data = (
                best_seller is not None
                or bool(low_stock_products)
                or bool(out_of_stock_products)
            )
            total_orders = metrics.get("total_orders", 0)
            total_sales = metrics.get(
                "total_sales",
                sales.get("total_sales", 0),
            )
            average_order_value = metrics.get(
                "average_order_value",
                sales.get("average_order_value", 0),
            )
            order_status_counts = {
                "completed": metrics.get("completed_orders", 0),
                "pending": metrics.get("pending_orders", 0),
                "processing": metrics.get("processing_orders", 0),
                "delayed": metrics.get("delayed_orders", 0),
                "cancelled": metrics.get("cancelled_orders", 0),
                "returned": metrics.get("returned_orders", 0),
            }
            # Keep the distribution exhaustive without misclassifying unfamiliar statuses.
            order_status_counts["other"] = max(
                0, total_orders - sum(order_status_counts.values())
            )
            recommendations = self._dashboard_recommendations(
                metrics,
                inventory,
            )
            inventory_risk_level = (
                inventory.get("risk_level", "Low")
                if has_inventory_data
                else "Not Available"
            )
            dashboard = {
                "metrics": {
                    "total_sales": total_sales,
                    "average_order_value": average_order_value,
                    "highest_order": {
                        "value": (
                            highest_order.get("total", 0)
                            if highest_order
                            else 0
                        ),
                        "customer": (
                            highest_order.get("customer")
                            if highest_order
                            else None
                        ),
                        "order_id": (
                            highest_order.get("id")
                            if highest_order
                            else None
                        ),
                    },
                    "total_orders": total_orders,
                    "completed_orders": order_status_counts[
                        "completed"
                    ],
                    "pending_orders": order_status_counts["pending"],
                    "processing_orders": order_status_counts["processing"],
                    "delayed_orders": order_status_counts["delayed"],
                    "cancelled_orders": order_status_counts[
                        "cancelled"
                    ],
                    "returned_orders": order_status_counts["returned"],
                    "low_stock_product_count": len(
                        low_stock_products
                    ),
                    "out_of_stock_product_count": len(
                        out_of_stock_products
                    ),
                    "best_selling_product": best_seller,
                    "inventory_risk_level": inventory_risk_level,
                },
                "order_status_counts": order_status_counts,
                "inventory": {
                    "available": has_inventory_data,
                    "low_stock_products": low_stock_products,
                    "out_of_stock_products": out_of_stock_products,
                    "best_selling_product": best_seller,
                    "risk_level": inventory_risk_level,
                },
                "recommendations": recommendations,
            }

            dashboard_data = {
                "العنوان": "تحليل شامل للمتجر",
                "ملخص الطلبات": {
                    "مستوى الخطورة": (
                        "مرتفع"
                        if orders["risk_level"] == "High"
                        else "منخفض"
                    ),
                    "الملخص": orders["summary"],
                },
                "ملخص المبيعات": {
                    "إجمالي المبيعات": f"{sales['total_sales']} ريال",
                    "متوسط قيمة الطلب": (
                        f"{sales['average_order_value']} ريال"
                    ),
                    "أعلى طلب": (
                        highest_order["customer"]
                        if highest_order
                        else "لا توجد بيانات"
                    ),
                },
                "ملخص المخزون": {
                    "مستوى الخطورة": (
                        "مرتفع"
                        if inventory["risk_level"] == "High"
                        else (
                            "منخفض"
                            if has_inventory_data
                            else "غير متاح"
                        )
                    ),
                    "الملخص": inventory["summary"],
                    "المنتج الأكثر مبيعًا": (
                        best_seller["name"]
                        if best_seller
                        else "لا توجد بيانات"
                    ),
                },
                "أهم التوصيات": recommendations,
                "dashboard": dashboard,
            }

            if business_insights:
                dashboard_data["business_insights"] = business_insights

            return {
                "type": "dashboard",
                "data": dashboard_data,
            }

        return {
            "type": "message",
            "data": {
                "title": "رد StorePilot AI",
                "category": "general",
                "risk_level": None,
                "summary": "تمت معالجة طلبك.",
                "details": result,
                "recommendations": [],
            },
        }

    @staticmethod
    def _dashboard_recommendations(metrics, inventory):
        recommendations = []
        total_orders = metrics.get("total_orders", 0)
        delayed = metrics.get("delayed_orders", 0)
        cancelled = metrics.get("cancelled_orders", 0)
        returned = metrics.get("returned_orders", 0)
        cancellation_rate = metrics.get("cancellation_rate", 0)
        low_stock = inventory.get("low_stock_products", [])
        out_of_stock = inventory.get("out_of_stock_products", [])

        if delayed:
            recommendations.append({
                "title": "معالجة الطلبات المتأخرة",
                "description": (
                    f"يوجد {delayed} طلب متأخر؛ راجع حالته وتواصل "
                    "مع العميل وشركة الشحن."
                ),
                "priority": "high",
                "category": "shipping",
            })

        if cancelled and (cancellation_rate >= 10 or cancelled >= 3):
            recommendations.append({
                "title": "مراجعة أسباب إلغاء الطلبات",
                "description": (
                    f"تم إلغاء {cancelled} طلب من أصل {total_orders}؛ "
                    "حلل أسباب الإلغاء وحدد الإجراء التصحيحي."
                ),
                "priority": "high" if cancellation_rate >= 20 else "medium",
                "category": "orders",
            })

        if returned:
            recommendations.append({
                "title": "تحليل الطلبات المرتجعة",
                "description": (
                    f"يوجد {returned} طلب مرتجع؛ راجع أسباب الإرجاع "
                    "وجودة المنتج وتجربة التسليم."
                ),
                "priority": "medium",
                "category": "orders",
            })

        if out_of_stock:
            recommendations.append({
                "title": "إعادة توفير المنتجات النافدة",
                "description": (
                    f"يوجد {len(out_of_stock)} منتج نافد من المخزون؛ "
                    "ابدأ بإعادة توفير المنتجات الأعلى مبيعًا."
                ),
                "priority": "high",
                "category": "inventory",
            })

        if low_stock:
            recommendations.append({
                "title": "متابعة المنتجات منخفضة المخزون",
                "description": (
                    f"يوجد {len(low_stock)} منتج منخفض المخزون؛ "
                    "خطط لإعادة التوريد قبل نفاد الكمية."
                ),
                "priority": "medium",
                "category": "inventory",
            })

        sold_total = inventory.get("total_units_sold", 0)
        best_seller = inventory.get("best_selling_product")
        best_sold = (
            max(float(best_seller.get("sold", 0)), 0)
            if best_seller
            else 0
        )

        if best_seller and sold_total and best_sold / sold_total >= 0.5:
            recommendations.append({
                "title": "مراقبة الاعتماد على المنتج الأعلى مبيعًا",
                "description": (
                    f"يمثل المنتج «{best_seller['name']}» حصة كبيرة من "
                    "الوحدات المباعة؛ حافظ على توفره وراقب تركّز المبيعات."
                ),
                "priority": "medium",
                "category": "sales",
            })

        if not recommendations:
            recommendations.append({
                "title": "المحافظة على الأداء الحالي",
                "description": (
                    "لا تظهر مؤشرات تشغيلية رئيسية تحتاج إلى تدخل "
                    "فوري في البيانات الحالية."
                ),
                "priority": "low",
                "category": "general",
            })

        return recommendations

    @staticmethod
    def _format_city_analytics(city_result):
        query_type = city_result["query_type"]

        if query_type == "no_city_data":
            return {
                "type": "message",
                "data": {
                    "title": "تحليل المدن",
                    "category": "city",
                    "risk_level": None,
                    "summary": (
                        "لا تتوفر بيانات مدن في الطلبات المرفوعة."
                    ),
                    "details": {},
                    "recommendations": [],
                },
            }

        if query_type == "specific_city":
            city = city_result["requested_city"]
            display_city = CityAnalyticsAgent._display_city(
                city["city"]
            )
            sales = ResponseFormatter._format_number(
                city["total_sales"]
            )
            city_percentage = ResponseFormatter._percentage(
                city["total_sales"],
                city_result["total_sales"],
            )
            summary = (
                f"إجمالي مبيعات {display_city} هو {sales} ريال."
            )
            details = {
                "المدينة": display_city,
                "إجمالي المبيعات": f"{sales} ريال",
                "عدد الطلبات": city["order_count"],
                "النسبة من مبيعات المتجر": (
                    f"{city_percentage}%"
                ),
            }
            recommendations = []
        elif query_type == "ranking":
            ranking = [
                {
                    "المدينة": CityAnalyticsAgent._display_city(
                        city["city"]
                    ),
                    "إجمالي المبيعات": (
                        f"{ResponseFormatter._format_number(city['total_sales'])} "
                        "ريال"
                    ),
                    "عدد الطلبات": city["order_count"],
                }
                for city in city_result["city_sales_breakdown"]
            ]
            summary = "ترتيب المدن حسب إجمالي المبيعات."
            details = {"ترتيب المدن": ranking}
            recommendations = []
        elif query_type == "top_order_count":
            city = city_result["top_city_by_order_count"]
            display_city = CityAnalyticsAgent._display_city(
                city["city"]
            )
            summary = (
                f"المدينة ذات أكبر عدد من الطلبات هي "
                f"{display_city} بعدد {city['order_count']} طلب."
            )
            details = {
                "المدينة": display_city,
                "عدد الطلبات": city["order_count"],
            }
            recommendations = []
        else:
            city_name = city_result["top_city_by_sales"]
            display_city = CityAnalyticsAgent._display_city(
                city_name
            )
            sales = ResponseFormatter._format_number(
                city_result["top_city_sales"]
            )
            city_percentage = ResponseFormatter._percentage(
                city_result["top_city_sales"],
                city_result["total_sales"],
            )
            summary = (
                f"أفضل مدينة من حيث المبيعات هي {display_city}، "
                f"بإجمالي مبيعات {sales} ريال."
            )
            details = {
                "المدينة": display_city,
                "إجمالي المبيعات": f"{sales} ريال",
                "النسبة من مبيعات المتجر": (
                    f"{city_percentage}%"
                ),
            }
            breakdown = city_result["city_sales_breakdown"]

            if len(breakdown) > 1:
                second = breakdown[1]
                details["المقارنة مع المدينة الثانية"] = (
                    f"{CityAnalyticsAgent._display_city(second['city'])}: "
                    f"{ResponseFormatter._format_number(second['total_sales'])} "
                    "ريال"
                )

            recommendations = [
                (
                    f"اختبار نشاط تسويقي محدود في {display_city} "
                    "وقياس أثره قبل التوسع."
                )
            ]

        return {
            "type": "message",
            "data": {
                "title": "تحليل المبيعات حسب المدينة",
                "category": "city",
                "risk_level": None,
                "summary": summary,
                "details": details,
                "recommendations": recommendations,
            },
        }

    @staticmethod
    def _format_number(value):
        if isinstance(value, float) and value.is_integer():
            value = int(value)

        return f"{value:,}"

    @staticmethod
    def _percentage(value, total):
        return round((value / total) * 100, 2) if total else 0
