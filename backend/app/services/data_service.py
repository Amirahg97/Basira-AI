import json
from pathlib import Path


class DataService:
    DATA_DIRECTORY = Path(__file__).resolve().parents[3] / "data"

    @staticmethod
    def load_orders():
        orders_path = DataService.DATA_DIRECTORY / "orders.json"

        with orders_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    @staticmethod
    def load_products():
        products_path = DataService.DATA_DIRECTORY / "products.json"

        with products_path.open("r", encoding="utf-8") as file:
            return json.load(file)

    @staticmethod
    def load_demo_store():
        demo_path = DataService.DATA_DIRECTORY / "demo_store.json"

        with demo_path.open("r", encoding="utf-8") as file:
            return json.load(file)
