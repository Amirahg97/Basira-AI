from collections import defaultdict
from statistics import median

import pandas as pd
from backend.app.services.status_definitions import OrderStatusGroups


class BusinessInsightsEngine:
    DELAYED_RISK_PERCENTAGE = 20
    PENDING_RISK_PERCENTAGE = 40
    CUSTOMER_CONCENTRATION_PERCENTAGE = 50
    STRONG_AVERAGE_ORDER_VALUE = 500
    HEALTHY_FULFILLMENT_PERCENTAGE = 70
    STATUS_ALIASES = {
        "delayed": "Delayed",
        "late": "Delayed",
        "متأخر": "Delayed",
        "متاخر": "Delayed",
        "pending": "Pending",
        "قيد الانتظار": "Pending",
        "processing": "Processing",
        "قيد المعالجة": "Processing",
        "shipped": "Shipped",
        "تم الشحن": "Shipped",
        "delivered": "Delivered",
        "تم التوصيل": "Delivered",
        "completed": "Completed",
        "مكتمل": "Completed",
        "cancelled": "Cancelled",
        "canceled": "Cancelled",
        "ملغي": "Cancelled",
        "ملغى": "Cancelled",
        "returned": "Returned",
        "مرتجع": "Returned",
        "refunded": "Refunded",
        "مسترجع": "Refunded",
    }

    def analyze(self, orders):
        orders = self._clean_orders(orders)
        total_orders = len(orders)
        total_sales = sum(order["total"] for order in orders)
        average_order_value = (
            total_sales / total_orders
            if total_orders
            else 0
        )
        delayed_records = self._orders_with_status(
            orders,
            "Delayed",
        )
        pending_records = self._orders_with_status(
            orders,
            "Pending",
        )
        processing_records = self._orders_with_status(
            orders,
            "Processing",
        )
        shipped_records = self._orders_with_status(
            orders,
            "Shipped",
        )
        delivered_records = self._orders_with_status(
            orders,
            "Delivered",
        )
        cancelled_records = self._orders_with_status(
            orders,
            "Cancelled",
        )
        returned_records = [
            order for order in orders
            if OrderStatusGroups.contains(
                order,
                OrderStatusGroups.RETURNED,
            )
        ]
        completed_records = [
            order for order in orders
            if OrderStatusGroups.contains(
                order, OrderStatusGroups.COMPLETED
            )
        ]
        fulfilled_records = [
            order for order in orders
            if OrderStatusGroups.contains(
                order, OrderStatusGroups.FULFILLED
            )
        ]
        delayed_percentage = self._percentage(
            len(delayed_records),
            total_orders,
        )
        pending_percentage = self._percentage(
            len(pending_records),
            total_orders,
        )
        fulfillment_rate = self._percentage(
            len(fulfilled_records),
            total_orders,
        )
        customer_sales_breakdown = self._group_breakdown(
            orders,
            "customer",
            "customer",
        )
        top_customer = (
            customer_sales_breakdown[0]
            if customer_sales_breakdown
            else None
        )
        customer_order_breakdown = sorted(
            customer_sales_breakdown,
            key=lambda item: (
                item["order_count"],
                item["total_sales"],
            ),
            reverse=True,
        )
        top_customer_by_orders = (
            customer_order_breakdown[0]
            if customer_order_breakdown
            else None
        )
        city_sales_breakdown = self._city_sales_breakdown(orders)
        top_city = (
            city_sales_breakdown[0]
            if city_sales_breakdown
            else None
        )
        highest_order = (
            max(orders, key=lambda order: order["total"])
            if orders
            else None
        )
        lowest_order = (
            min(orders, key=lambda order: order["total"])
            if orders
            else None
        )
        customer_concentration = (
            self._percentage(
                top_customer["total_sales"],
                total_sales,
            )
            if top_customer and total_sales
            else 0
        )
        repeat_customers = self._repeat_customers(orders)
        city_order_breakdown = sorted(
            city_sales_breakdown,
            key=lambda item: (
                item["order_count"],
                item["total_sales"],
            ),
            reverse=True,
        )
        top_city_by_orders = (
            city_order_breakdown[0]
            if city_order_breakdown
            else None
        )
        completed_count = len(completed_records)
        open_orders = (
            len(pending_records) + len(processing_records)
        )
        date_metrics = self._date_metrics(orders)

        metrics = {
            "total_orders": total_orders,
            "total_sales": total_sales,
            "average_order_value": round(
                average_order_value,
                2,
            ),
            "median_order_value": (
                round(median(order["total"] for order in orders), 2)
                if orders
                else 0
            ),
            "delayed_orders": len(delayed_records),
            "delayed_order_percentage": delayed_percentage,
            "pending_orders": len(pending_records),
            "pending_order_percentage": pending_percentage,
            "processing_orders": len(processing_records),
            "processing_percentage": self._percentage(
                len(processing_records),
                total_orders,
            ),
            "shipped_orders": len(shipped_records),
            "shipped_percentage": self._percentage(
                len(shipped_records),
                total_orders,
            ),
            "delivered_orders": len(delivered_records),
            "delivered_percentage": self._percentage(
                len(delivered_records),
                total_orders,
            ),
            "delivered_rate": self._percentage(
                len(delivered_records),
                total_orders,
            ),
            "cancelled_orders": len(cancelled_records),
            "cancelled_percentage": self._percentage(
                len(cancelled_records),
                total_orders,
            ),
            "returned_orders": len(returned_records),
            "returned_percentage": self._percentage(
                len(returned_records),
                total_orders,
            ),
            "completed_orders": completed_count,
            "completion_rate": self._percentage(
                completed_count,
                total_orders,
            ),
            "fulfillment_rate": fulfillment_rate,
            "top_customer_by_sales": top_customer,
            "top_customer_sales": (
                top_customer["total_sales"]
                if top_customer
                else 0
            ),
            "top_customer_by_orders": top_customer_by_orders,
            "top_customer_order_count": (
                top_customer_by_orders["order_count"]
                if top_customer_by_orders
                else 0
            ),
            "customer_sales_breakdown": customer_sales_breakdown,
            "customer_order_breakdown": customer_order_breakdown,
            "top_customer_sales_percentage": (
                customer_concentration
            ),
            "customer_sales_concentration_percentage": (
                customer_concentration
            ),
            "top_city_by_sales": top_city,
            "top_city_sales": (
                top_city["total_sales"]
                if top_city
                else 0
            ),
            "city_sales_breakdown": city_sales_breakdown,
            "top_city_by_orders": top_city_by_orders,
            "top_city_order_count": (
                top_city_by_orders["order_count"]
                if top_city_by_orders
                else 0
            ),
            "city_order_breakdown": city_order_breakdown,
            "city_sales_concentration_percentage": (
                self._percentage(
                    top_city["total_sales"],
                    total_sales,
                )
                if top_city and total_sales
                else 0
            ),
            "highest_order": highest_order,
            "lowest_order": lowest_order,
            "repeat_customers": repeat_customers,
            "repeat_customer_percentage": self._percentage(
                len(repeat_customers),
                len(customer_sales_breakdown),
            ),
            "open_orders": open_orders,
            "open_order_percentage": self._percentage(
                open_orders,
                total_orders,
            ),
            "cancellation_rate": self._percentage(
                len(cancelled_records),
                total_orders,
            ),
            "delayed_sales_value": sum(
                order["total"] for order in delayed_records
            ),
            "pending_sales_value": sum(
                order["total"] for order in pending_records
            ),
            "processing_sales_value": sum(
                order["total"] for order in processing_records
            ),
            **date_metrics,
        }
        risks = self._detect_risks(metrics)
        opportunities = self._detect_opportunities(metrics)

        return {
            "metrics": metrics,
            "risks": risks,
            "opportunities": opportunities,
            "records": {
                "delayed_orders": delayed_records,
                "pending_orders": pending_records,
                "processing_orders": processing_records,
                "shipped_orders": shipped_records,
                "completed_orders": completed_records,
                "fulfilled_orders": fulfilled_records,
                "returned_orders": returned_records,
            },
        }

    @staticmethod
    def public_view(insights):
        return {
            "metrics": insights["metrics"],
            "risks": insights["risks"],
            "opportunities": insights["opportunities"],
        }

    def _detect_risks(self, metrics):
        risks = []

        if metrics["total_orders"] == 0:
            return [
                {
                    "code": "empty_dataset",
                    "severity": "critical",
                    "message": "لا توجد بيانات طلبات متاحة للتحليل.",
                }
            ]

        if (
            metrics["delayed_order_percentage"]
            >= self.DELAYED_RISK_PERCENTAGE
        ):
            risks.append(
                {
                    "code": "high_delayed_orders",
                    "severity": "critical",
                    "message": (
                        "نسبة الطلبات المتأخرة هي "
                        f"{metrics['delayed_order_percentage']}% "
                        "وتحتاج إلى معالجة فورية."
                    ),
                    "value": metrics[
                        "delayed_order_percentage"
                    ],
                }
            )

        if (
            metrics["pending_order_percentage"]
            >= self.PENDING_RISK_PERCENTAGE
        ):
            risks.append(
                {
                    "code": "high_pending_orders",
                    "severity": "high",
                    "message": (
                        "نسبة الطلبات قيد الانتظار هي "
                        f"{metrics['pending_order_percentage']}%."
                    ),
                    "value": metrics[
                        "pending_order_percentage"
                    ],
                }
            )

        if (
            metrics["top_customer_sales_percentage"]
            >= self.CUSTOMER_CONCENTRATION_PERCENTAGE
        ):
            risks.append(
                {
                    "code": "customer_sales_concentration",
                    "severity": "high",
                    "message": (
                        "يمثل العميل "
                        f"{metrics['top_customer_by_sales']['customer']} "
                        f"{metrics['top_customer_sales_percentage']}% "
                        "من إجمالي المبيعات."
                    ),
                    "value": metrics[
                        "top_customer_sales_percentage"
                    ],
                }
            )

        if metrics["shipped_orders"] == 0:
            risks.append(
                {
                    "code": "no_shipped_orders",
                    "severity": "high",
                    "message": "لا توجد طلبات مشحونة في البيانات الحالية.",
                    "value": 0,
                }
            )

        return risks

    def _detect_opportunities(self, metrics):
        opportunities = []

        if metrics["total_orders"] == 0:
            return opportunities

        if (
            metrics["average_order_value"]
            >= self.STRONG_AVERAGE_ORDER_VALUE
        ):
            opportunities.append(
                {
                    "code": "strong_average_order_value",
                    "message": (
                        "متوسط قيمة الطلب هو "
                        f"{metrics['average_order_value']} ويمكن البناء "
                        "عليه."
                    ),
                }
            )

        if metrics["top_city_by_sales"] is not None:
            opportunities.append(
                {
                    "code": "best_performing_city",
                    "message": (
                        "المدينة الأعلى مبيعات هي "
                        f"{metrics['top_city_by_sales']['city']} بإجمالي "
                        f"{metrics['top_city_by_sales']['total_sales']}."
                    ),
                }
            )

        if metrics["repeat_customers"]:
            opportunities.append(
                {
                    "code": "repeat_customer_potential",
                    "message": (
                        f"يوجد {len(metrics['repeat_customers'])} "
                        "من العملاء المتكررين يمكن دعم الاحتفاظ بهم."
                    ),
                }
            )

        if (
            metrics["fulfillment_rate"]
            >= self.HEALTHY_FULFILLMENT_PERCENTAGE
        ):
            opportunities.append(
                {
                    "code": "healthy_fulfillment_rate",
                    "message": (
                        "معدل تنفيذ وشحن الطلبات هو "
                        f"{metrics['fulfillment_rate']}% ويعد صحيًا."
                    ),
                }
            )

        return opportunities

    @staticmethod
    def _orders_with_status(orders, status):
        return [
            order
            for order in orders
            if str(order.get("status", "")).strip().lower()
            == status.lower()
        ]

    @staticmethod
    def _percentage(value, total):
        return round((value / total) * 100, 2) if total else 0

    @staticmethod
    def _top_group(
        orders,
        group_key,
        output_key,
        ignore_empty=False,
    ):
        grouped = defaultdict(
            lambda: {"total_sales": 0, "order_count": 0}
        )

        for order in orders:
            group_value = str(
                order.get(group_key, "")
            ).strip()

            if ignore_empty and not group_value:
                continue

            grouped[group_value]["total_sales"] += order["total"]
            grouped[group_value]["order_count"] += 1

        if not grouped:
            return None

        group_value, values = max(
            grouped.items(),
            key=lambda item: (
                item[1]["total_sales"],
                item[1]["order_count"],
            ),
        )

        return {
            output_key: group_value,
            "total_sales": values["total_sales"],
            "order_count": values["order_count"],
        }

    @staticmethod
    def _repeat_customers(orders):
        counts = defaultdict(
            lambda: {"display": "", "count": 0}
        )

        for order in orders:
            customer = str(order.get("customer", "")).strip()

            if customer:
                key = customer.casefold()
                counts[key]["display"] = (
                    counts[key]["display"] or customer
                )
                counts[key]["count"] += 1

        return [
            {
                "customer": values["display"],
                "order_count": values["count"],
            }
            for values in counts.values()
            if values["count"] > 1
        ]

    @staticmethod
    def _city_sales_breakdown(orders):
        return BusinessInsightsEngine._group_breakdown(
            orders,
            "city",
            "city",
            ignore_empty=True,
        )

    @staticmethod
    def _group_breakdown(
        orders,
        group_key,
        output_key,
        ignore_empty=False,
    ):
        grouped = defaultdict(
            lambda: {
                "display": "",
                "total_sales": 0,
                "order_count": 0,
            }
        )

        for order in orders:
            display = str(order.get(group_key, "")).strip()

            if ignore_empty and not display:
                continue

            key = display.casefold()
            grouped[key]["display"] = (
                grouped[key]["display"] or display
            )
            grouped[key]["total_sales"] += order["total"]
            grouped[key]["order_count"] += 1

        return sorted(
            [
                {
                    output_key: values["display"],
                    "total_sales": values["total_sales"],
                    "order_count": values["order_count"],
                }
                for values in grouped.values()
            ],
            key=lambda item: (
                item["total_sales"],
                item["order_count"],
                str(item[output_key]),
            ),
            reverse=True,
        )

    @classmethod
    def _clean_orders(cls, orders):
        cleaned = []

        for source in orders:
            order = dict(source)
            raw_total = order.get(
                "total",
                order.get("sales", 0),
            )

            try:
                if isinstance(raw_total, str):
                    raw_total = (
                        raw_total.replace(",", "")
                        .replace("٬", "")
                        .replace("SAR", "")
                        .replace("ريال", "")
                        .strip()
                    )

                total = float(raw_total)
                if total.is_integer():
                    total = int(total)
            except (TypeError, ValueError):
                total = 0

            status_text = str(
                order.get("status", "")
            ).strip()
            order["total"] = total
            order["customer"] = str(
                order.get("customer", "")
            ).strip()
            order["city"] = str(
                order.get("city", "")
            ).strip()
            order["status"] = cls.STATUS_ALIASES.get(
                status_text.casefold(),
                status_text,
            )
            cleaned.append(order)

        return cleaned

    @staticmethod
    def _date_metrics(orders):
        grouped = defaultdict(
            lambda: {"sales": 0, "orders": 0}
        )

        for order in orders:
            raw_date = order.get("date", "")

            if raw_date in ("", None):
                continue

            parsed = pd.to_datetime(raw_date, errors="coerce")

            if pd.isna(parsed):
                continue

            date_key = parsed.date().isoformat()
            grouped[date_key]["sales"] += order["total"]
            grouped[date_key]["orders"] += 1

        if not grouped:
            return {
                "first_order_date": None,
                "last_order_date": None,
                "sales_by_date": [],
                "orders_by_date": [],
                "sales_trend": None,
                "order_trend": None,
            }

        dates = sorted(grouped)
        sales_by_date = [
            {"date": date, "sales": grouped[date]["sales"]}
            for date in dates
        ]
        orders_by_date = [
            {"date": date, "orders": grouped[date]["orders"]}
            for date in dates
        ]

        return {
            "first_order_date": dates[0],
            "last_order_date": dates[-1],
            "sales_by_date": sales_by_date,
            "orders_by_date": orders_by_date,
            "sales_trend": BusinessInsightsEngine._trend(
                [item["sales"] for item in sales_by_date]
            ),
            "order_trend": BusinessInsightsEngine._trend(
                [item["orders"] for item in orders_by_date]
            ),
        }

    @staticmethod
    def _trend(values):
        if len(values) < 2:
            return "stable"

        if values[-1] > values[0]:
            return "up"

        if values[-1] < values[0]:
            return "down"

        return "stable"
