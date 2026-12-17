
from tracking_api.models import OrderCreate
from tracking_api.repository import InMemoryOrderRepository


class OrderService:

    def __init__(self, repository: InMemoryOrderRepository):
        self.repository = repository

    def create_order(self, order: OrderCreate):
        return self.repository.create_order(order)

    def get_order(self, order_id: str):
        return self.repository.get_order(order_id)

    def list_orders(
        self,
        status: str | None = None,
        limit: int = 10,
        offset: int = 0
    ):
        return self.repository.list_orders(
            status=status,
            limit=limit,
            offset=offset
        )

    def cancel_order(self, order_id: str):
        return self.repository.cancel_order(order_id)
