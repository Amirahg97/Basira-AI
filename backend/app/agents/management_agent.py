from backend.app.agents.inventory_agent import InventoryAgent
from backend.app.agents.orders_agent import OrdersAgent
from backend.app.agents.sales_agent import SalesAgent
from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)


class ManagementAgent:
    CUSTOMER_DISPLAY_NAMES = {
        "Ahmed": ("أحمد", "العميل", "للعميل"),
        "Maha": ("مها", "العميلة", "للعميلة"),
        "Sara": ("سارة", "العميلة", "للعميلة"),
    }
    CUSTOMER_RISK_STATUSES = {
        "cancelled",
        "failed",
        "refunded",
        "returned",
    }

    def __init__(
        self,
        orders,
        products,
        business_insights=None,
    ):
        self.orders = orders
        self.products = products
        self.business_insights = (
            business_insights
            or BusinessInsightsEngine().analyze(orders)
        )

    def recommend_first_decision(self):
        inventory_result = InventoryAgent(
            self.products
        ).analyze_inventory()
        sales_result = SalesAgent(
            self.orders,
            self.business_insights,
        ).analyze_sales()

        delayed_orders = self.business_insights["records"][
            "delayed_orders"
        ]
        customer_risk_orders = [
            order
            for order in self.orders
            if str(order.get("status", "")).strip().lower()
            in self.CUSTOMER_RISK_STATUSES
        ]
        pending_orders = self.business_insights["records"][
            "pending_orders"
        ]
        risk_codes = {
            risk["code"]
            for risk in self.business_insights["risks"]
        }
        low_stock_products = inventory_result[
            "low_stock_products"
        ]
        if delayed_orders:
            order = delayed_orders[0]
            customer_name, customer_label, customer_dative = (
                self._customer_display(order["customer"])
            )

            return self._result(
                priority="orders",
                risk_level="High",
                decision=(
                    f"معالجة الطلب المتأخر {customer_dative} "
                    f"{customer_name} قبل أي مبادرة أخرى."
                ),
                reason=(
                    "حالة الطلب مسجلة كطلب متأخر، وهي أعلى مخاطرة "
                    "مباشرة على تجربة العميل."
                ),
                immediate_action=[
                    f"التواصل مع {customer_label} "
                    f"{customer_name} فورًا.",
                    "مراجعة حالة الشحن مع شركة التوصيل.",
                    "تحديد موعد واضح لتسليم الطلب.",
                    f"تحديث {customer_label} بحالة الطلب.",
                ],
                expected_impact=(
                    "تقليل احتمالية الشكوى أو الإلغاء، وتحسين سرعة "
                    f"معالجة الطلب وتجربة {customer_label}."
                ),
                secondary_priorities=self._secondary_priorities(
                    delayed_orders,
                    customer_risk_orders,
                    low_stock_products,
                    sales_result,
                    excluded_priority="orders",
                ),
            )

        if customer_risk_orders:
            order = customer_risk_orders[0]
            customer_name, customer_label, customer_dative = (
                self._customer_display(order["customer"])
            )

            return self._result(
                priority="customer_risk",
                risk_level="High",
                decision=(
                    f"مراجعة الطلب المرتبط {customer_dative} "
                    f"{customer_name} قبل أي مبادرة أخرى."
                ),
                reason=(
                    f"حالة الطلب الحالية هي {order['status']}، "
                    "ما يجعلها مخاطرة مباشرة مرتبطة بالعميل."
                ),
                immediate_action=[
                    f"التواصل مع {customer_label} "
                    f"{customer_name} فورًا.",
                    "التحقق من سبب حالة الطلب الحالية.",
                    "تحديد الإجراء التصحيحي المناسب للطلب.",
                    f"تحديث {customer_label} بحالة الطلب.",
                ],
                expected_impact=(
                    "الحد من أثر مشكلة الطلب على العميل ومنع استمرارها "
                    "دون معالجة."
                ),
                secondary_priorities=self._secondary_priorities(
                    delayed_orders,
                    customer_risk_orders,
                    low_stock_products,
                    sales_result,
                    excluded_priority="orders",
                ),
            )

        if (
            "high_pending_orders" in risk_codes
            and pending_orders
        ):
            order = pending_orders[0]
            customer_name, customer_label, _ = (
                self._customer_display(order["customer"])
            )

            return self._result(
                priority="orders",
                risk_level="High",
                decision=(
                    "بدء معالجة الطلبات قيد الانتظار قبل مبادرات "
                    "النمو الأخرى."
                ),
                reason=(
                    "نسبة الطلبات قيد الانتظار مرتفعة وفق مؤشرات "
                    "تنفيذ الطلبات الحالية."
                ),
                immediate_action=[
                    f"مراجعة طلب {customer_label} "
                    f"{customer_name} قيد الانتظار.",
                    "تحديد سبب عدم انتقال الطلب إلى الشحن.",
                    "تحديد موعد واضح لاستكمال الطلب.",
                    f"تحديث {customer_label} بحالة الطلب.",
                ],
                expected_impact=(
                    "خفض تراكم الطلبات قيد الانتظار وتحسين معدل تنفيذ "
                    "الطلبات."
                ),
                secondary_priorities=[],
            )

        if "no_shipped_orders" in risk_codes:
            return self._result(
                priority="orders",
                risk_level="High",
                decision=(
                    "معالجة توقف شحن الطلبات قبل أي مبادرة أخرى."
                ),
                reason=(
                    "لا توجد طلبات مشحونة في البيانات الحالية."
                ),
                immediate_action=[
                    "مراجعة جميع الطلبات غير المشحونة.",
                    "التحقق من جاهزية شركة التوصيل.",
                    "تحديد الطلبات الجاهزة للشحن فورًا.",
                    "متابعة انتقال أول طلب إلى حالة الشحن.",
                ],
                expected_impact=(
                    "استعادة حركة تنفيذ الطلبات وتقليل تراكم الطلبات "
                    "غير المشحونة."
                ),
                secondary_priorities=[],
            )

        if low_stock_products:
            product = min(
                low_stock_products,
                key=lambda item: (item["stock"], -item["sold"]),
            )

            return self._result(
                priority="inventory",
                risk_level="High",
                decision=(
                    f"إعادة توفير المنتج {product['name']} أولًا."
                ),
                reason=(
                    f"المخزون المتبقي للمنتج هو {product['stock']}، "
                    f"بينما الكمية المباعة هي {product['sold']}."
                ),
                immediate_action=(
                    f"بدء طلب إعادة التوفير للمنتج {product['name']} "
                    "ومراجعة توفره للبيع."
                ),
                expected_impact=(
                    "تقليل خطر نفاد المنتج والمحافظة على استمرارية بيعه."
                ),
                secondary_priorities=self._secondary_priorities(
                    delayed_orders,
                    customer_risk_orders,
                    low_stock_products,
                    sales_result,
                    excluded_priority="inventory",
                ),
            )

        if self.orders and sales_result["total_sales"] < 5000:
            return self._result(
                priority="sales",
                risk_level="Low",
                decision=(
                    "إطلاق تحسين مبيعات موجه كأول قرار إداري."
                ),
                reason=(
                    f"إجمالي المبيعات الحالي هو "
                    f"{sales_result['total_sales']} ومتوسط قيمة الطلب "
                    f"{sales_result['average_order_value']}."
                ),
                immediate_action=(
                    "مراجعة العرض التسويقي الحالي واختيار حملة موجهة "
                    "لزيادة الطلبات."
                ),
                expected_impact=(
                    "خلق فرصة لتحسين المبيعات ومتوسط أداء الطلبات."
                ),
                secondary_priorities=self._secondary_priorities(
                    delayed_orders,
                    customer_risk_orders,
                    low_stock_products,
                    sales_result,
                    excluded_priority="sales",
                ),
            )

        if not self.orders and not self.products:
            return self._result(
                priority="data",
                risk_level="Low",
                decision=(
                    "استكمال بيانات الطلبات والمنتجات قبل اتخاذ قرار "
                    "تشغيلي."
                ),
                reason=(
                    "لا توجد بيانات طلبات أو منتجات متاحة لبناء أولوية "
                    "إدارية موثوقة."
                ),
                immediate_action=(
                    "رفع بيانات مكتملة للطلبات والمنتجات ثم إعادة التحليل."
                ),
                expected_impact=(
                    "تمكين الإدارة من اتخاذ قرار مبني على بيانات فعلية."
                ),
                secondary_priorities=[],
            )

        return self._result(
            priority="optimization",
            risk_level="Low",
            decision=(
                "الحفاظ على الأداء الحالي والبدء بمراجعة فرص التحسين."
            ),
            reason=(
                "لا تظهر البيانات الحالية طلبات متأخرة أو مخاطر مخزون "
                "منخفض أو فرصة مبيعات عاجلة."
            ),
            immediate_action=(
                "مراجعة مؤشرات الطلبات والمبيعات والمخزون دوريًا لتحديد "
                "أول فرصة قابلة للتحسين."
            ),
            expected_impact=(
                "الحفاظ على استقرار التشغيل واكتشاف فرص التحسين مبكرًا."
            ),
            secondary_priorities=[],
        )

    @staticmethod
    def _customer_display(customer):
        customer_text = str(customer).strip()

        return ManagementAgent.CUSTOMER_DISPLAY_NAMES.get(
            customer_text,
            (customer_text, "العميل", "للعميل"),
        )

    @staticmethod
    def _secondary_priorities(
        delayed_orders,
        customer_risk_orders,
        low_stock_products,
        sales_result,
        excluded_priority,
    ):
        priorities = []

        order_risk_count = (
            len(delayed_orders) + len(customer_risk_orders)
        )

        if excluded_priority == "orders" and order_risk_count > 1:
            priorities.append(
                "متابعة بقية مشكلات الطلبات المرتبطة بالعملاء."
            )

        if (
            excluded_priority == "inventory"
            and len(low_stock_products) > 1
        ):
            priorities.append(
                "إعادة توفير بقية المنتجات منخفضة المخزون."
            )

        return priorities

    @staticmethod
    def _result(
        priority,
        risk_level,
        decision,
        reason,
        immediate_action,
        expected_impact,
        secondary_priorities,
    ):
        return {
            "agent": "ManagementAgent",
            "priority": priority,
            "risk_level": risk_level,
            "decision": decision,
            "reason": reason,
            "immediate_action": immediate_action,
            "expected_impact": expected_impact,
            "secondary_priorities": secondary_priorities,
        }
