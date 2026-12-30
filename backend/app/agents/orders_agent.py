from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)


class OrdersAgent:
    def __init__(self, orders, business_insights=None):
        self.orders = orders
        self.business_insights = (
            business_insights
            or BusinessInsightsEngine().analyze(orders)
        )

    def analyze_delays(self):
        delayed_orders = self.business_insights["records"][
            "delayed_orders"
        ]
        delayed_count = self.business_insights["metrics"][
            "delayed_orders"
        ]

        if delayed_count == 0:
            summary = "\u0644\u0627 \u062a\u0648\u062c\u062f \u0637\u0644\u0628\u0627\u062a \u0645\u062a\u0623\u062e\u0631\u0629."
        elif delayed_count == 1:
            summary = "\u064a\u0648\u062c\u062f \u0637\u0644\u0628 \u0645\u062a\u0623\u062e\u0631 \u0648\u0627\u062d\u062f."
        elif delayed_count == 2:
            summary = "\u064a\u0648\u062c\u062f \u0637\u0644\u0628\u0627\u0646 \u0645\u062a\u0623\u062e\u0631\u0627\u0646."
        else:
            summary = (
                f"\u064a\u0648\u062c\u062f {delayed_count} "
                "\u0637\u0644\u0628\u0627\u062a \u0645\u062a\u0623\u062e\u0631\u0629."
            )

        if delayed_orders:
            first_customer = delayed_orders[0]["customer"]

            return {
                "agent": "OrdersAgent",
                "risk_level": "High",
                "summary": summary,
                "delayed_order_percentage": (
                    self.business_insights["metrics"][
                        "delayed_order_percentage"
                    ]
                ),
                "recommendations": [
                    (
                        "\u0627\u0644\u062a\u0648\u0627\u0635\u0644 "
                        f"\u0645\u0639 \u0627\u0644\u0639\u0645\u064a\u0644 {first_customer}."
                    ),
                    "\u0645\u0631\u0627\u062c\u0639\u0629 \u0623\u062f\u0627\u0621 \u0634\u0631\u0643\u0629 \u0627\u0644\u0634\u062d\u0646.",
                    "\u0625\u0639\u0637\u0627\u0621 \u0627\u0644\u0623\u0648\u0644\u0648\u064a\u0629 \u0644\u0644\u0637\u0644\u0628\u0627\u062a \u0627\u0644\u0645\u062a\u0623\u062e\u0631\u0629."
                ]
            }

        return {
            "agent": "OrdersAgent",
            "risk_level": "Low",
            "summary": summary,
            "delayed_order_percentage": 0,
            "recommendations": [
                "\u0627\u0644\u0627\u0633\u062a\u0645\u0631\u0627\u0631 \u0641\u064a \u0645\u062a\u0627\u0628\u0639\u0629 \u062a\u0646\u0641\u064a\u0630 \u0627\u0644\u0637\u0644\u0628\u0627\u062a."
            ]
        }
