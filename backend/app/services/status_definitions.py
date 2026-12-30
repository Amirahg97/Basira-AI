class OrderStatusGroups:
    """Canonical status semantics shared by all business calculations."""

    DELIVERED = frozenset({"Delivered"})
    FULFILLED = frozenset({"Shipped", "Delivered"})
    COMPLETED = frozenset({"Shipped", "Delivered", "Completed"})
    OPEN = frozenset({"Pending", "Processing"})
    DELAYED = frozenset({"Delayed"})
    CANCELLED = frozenset({"Cancelled"})
    RETURNED = frozenset({"Returned", "Refunded"})

    @classmethod
    def contains(cls, order, group):
        return str(order.get("status", "")).strip() in group
