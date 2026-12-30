from fastapi import APIRouter
from backend.app.services.data_service import DataService

router = APIRouter()


@router.get("/orders")
def get_orders():
    return {
        "orders": DataService.load_orders()
    }


@router.get("/orders/delayed")
def delayed_orders():
    orders = DataService.load_orders()

    delayed = [
        order
        for order in orders
        if order["status"] == "Delayed"
    ]

    return {
        "count": len(delayed),
        "orders": delayed
    }