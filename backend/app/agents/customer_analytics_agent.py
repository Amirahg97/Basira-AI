class CustomerAnalyticsAgent:
    def __init__(self, question, metrics):
        self.question = str(question)
        self.metrics = metrics

    def analyze(self):
        sales_ranking = self.metrics[
            "customer_sales_breakdown"
        ]
        order_ranking = self.metrics[
            "customer_order_breakdown"
        ]

        if not sales_ranking:
            return {
                "query_type": "no_customer_data",
                "customer_sales_breakdown": [],
            }

        requested = self._requested_customer(sales_ranking)
        normalized = self.question.casefold()

        if requested:
            query_type = "specific_customer"
        elif "رتب" in normalized or "rank" in normalized:
            query_type = "ranking"
        elif (
            "اكثر عميل طلب" in normalized
            or "أكثر عميل طلب" in self.question
            or "most orders" in normalized
            or "most frequent" in normalized
        ):
            query_type = "top_orders"
        else:
            query_type = "top_sales"

        return {
            "agent": "CustomerAnalyticsAgent",
            "query_type": query_type,
            "requested_customer": requested,
            "top_customer_by_sales": self.metrics[
                "top_customer_by_sales"
            ],
            "top_customer_sales": self.metrics[
                "top_customer_sales"
            ],
            "top_customer_by_orders": self.metrics[
                "top_customer_by_orders"
            ],
            "top_customer_order_count": self.metrics[
                "top_customer_order_count"
            ],
            "customer_sales_breakdown": sales_ranking,
            "customer_order_breakdown": order_ranking,
            "total_sales": self.metrics["total_sales"],
        }

    def _requested_customer(self, ranking):
        normalized_question = self.question.casefold()

        for item in ranking:
            customer = str(item["customer"]).strip()

            if customer and customer.casefold() in normalized_question:
                return item

        return None
