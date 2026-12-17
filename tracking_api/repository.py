
from dataclasses import dataclass
from decimal import Decimal

from tracking_api.models import OrderCreate
from tracking_api.errors import OrderNotFound, InvalidOrderState


@dataclass
class StoredOrder:
    order_id: str
    order: OrderCreate
    status: str
    total: Decimal
    awb: str = ""
    shipment_in_transit: bool = False

    def __post_init__(self):
        if not self.awb:
            self.awb = self.order_id


class InMemoryOrderRepository:

    def __init__(self):
        self._orders: dict[str, StoredOrder] = {}
        self._next_order_number = 1001

    def create_order(self, order: OrderCreate) -> StoredOrder:
        order_id = f"ORD-{self._next_order_number}"
        self._next_order_number += 1

        total = sum(
            (item.qty * item.unit_price for item in order.items),
            Decimal("0.00")
        )

        stored_order = StoredOrder(
            order_id=order_id,
            order=order,
            status="CREATED",
            total=total
        )

        self._orders[order_id] = stored_order
        return stored_order

    def get_order(self, order_id: str) -> StoredOrder:
        if order_id not in self._orders:
            raise OrderNotFound(order_id)

        return self._orders[order_id]

    def list_orders(
        self,
        status: str | None = None,
        limit: int = 10,
        offset: int = 0
    ):
        filtered_orders = list(self._orders.values())

        if status is not None:
            filtered_orders = [
                order for order in filtered_orders
                if order.status == status
            ]

        total_count = len(filtered_orders)
        paginated_orders = filtered_orders[offset:offset + limit]

        return paginated_orders, total_count

    def cancel_order(self, order_id: str) -> None:
        order = self.get_order(order_id)

        if order.shipment_in_transit:
            raise InvalidOrderState(
                "Cannot cancel an order with a shipment in transit."
            )

        order.status = "CANCELLED"
