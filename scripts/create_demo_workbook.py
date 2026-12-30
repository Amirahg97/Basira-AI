import json
from pathlib import Path
import sys

from openpyxl import Workbook


PROJECT_DIRECTORY = Path(__file__).resolve().parents[1]
DEFAULT_DESTINATION = PROJECT_DIRECTORY / "demo" / "basira-demo.xlsx"


def create_demo_workbook(destination=DEFAULT_DESTINATION):
    destination = Path(destination)
    data_directory = PROJECT_DIRECTORY / "data"

    with (data_directory / "orders.json").open(encoding="utf-8") as source:
        orders = json.load(source)

    with (data_directory / "products.json").open(encoding="utf-8") as source:
        products = json.load(source)

    workbook = Workbook()
    order_sheet = workbook.active
    order_sheet.title = "Orders"
    order_sheet.append(
        ["order_id", "customer", "status", "total", "city"]
    )

    for order in orders:
        order_sheet.append(
            [
                order.get("id"),
                order.get("customer"),
                order.get("status"),
                order.get("total"),
                order.get("city"),
            ]
        )

    product_sheet = workbook.create_sheet("Products")
    product_sheet.append(["id", "name", "stock", "sold"])

    for product in products:
        product_sheet.append(
            [
                product.get("id"),
                product.get("name"),
                product.get("stock"),
                product.get("sold"),
            ]
        )

    destination.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(destination)

    return destination


if __name__ == "__main__":
    selected_destination = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_DESTINATION
    )
    print(create_demo_workbook(selected_destination))
