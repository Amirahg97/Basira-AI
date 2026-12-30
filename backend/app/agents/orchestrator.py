from backend.app.agents.orders_agent import OrdersAgent
from backend.app.agents.sales_agent import SalesAgent
from backend.app.agents.inventory_agent import InventoryAgent
from backend.app.agents.city_analytics_agent import (
    CityAnalyticsAgent,
)
from backend.app.agents.management_agent import ManagementAgent
from backend.app.services.router_service import RouterService
from backend.app.services.data_service import DataService
from backend.app.services.business_insights import (
    BusinessInsightsEngine,
)


class StorePilotOrchestrator:
    def __init__(self, orders):
        self.orders = orders
        self.products = DataService.load_products()
        self.router_service = RouterService()
        self.business_insights = BusinessInsightsEngine().analyze(
            orders
        )

    def analyze_store(self):
        orders_agent = OrdersAgent(
            self.orders,
            self.business_insights,
        )
        sales_agent = SalesAgent(
            self.orders,
            self.business_insights,
        )
        inventory_agent = InventoryAgent(self.products)

        return {
            "store_status": "Analyzed",
            "agents_used": [
                "OrdersAgent",
                "SalesAgent",
                "InventoryAgent"
            ],
            "results": {
                "orders": orders_agent.analyze_delays(),
                "sales": sales_agent.analyze_sales(),
                "inventory": inventory_agent.analyze_inventory(),
            },
            "business_insights": (
                BusinessInsightsEngine.public_view(
                    self.business_insights
                )
            ),
        }

    def route_question(self, question: str):
        selected_agent = self.router_service.select_agent(question)

        if selected_agent == "OrdersAgent":
            orders_agent = OrdersAgent(
                self.orders,
                self.business_insights,
            )

            return {
                "selected_agent": "OrdersAgent",
                "result": orders_agent.analyze_delays()
            }

        if selected_agent == "SalesAgent":
            sales_agent = SalesAgent(
                self.orders,
                self.business_insights,
            )

            return {
                "selected_agent": "SalesAgent",
                "result": sales_agent.analyze_sales()
            }

        if selected_agent == "InventoryAgent":
            inventory_agent = InventoryAgent(self.products)

            return {
                "selected_agent": "InventoryAgent",
                "result": inventory_agent.analyze_inventory()
            }

        if selected_agent == "ManagementAgent":
            return {
                "selected_agent": "ManagementAgent",
                "result": ManagementAgent(
                    self.orders,
                    self.products,
                    self.business_insights,
                ).recommend_first_decision(),
            }

        if selected_agent == "CityAnalyticsAgent":
            return {
                "selected_agent": "CityAnalyticsAgent",
                "result": CityAnalyticsAgent(
                    self.orders,
                    question,
                    self.business_insights,
                ).analyze(),
            }

        if selected_agent == "All":
            return self.analyze_store()

        return {
            "selected_agent": "Unsupported",
            "result": {},
        }
