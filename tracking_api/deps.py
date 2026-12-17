
from fastapi import Depends, Header, HTTPException, Request, status

from tracking_api.config import settings
from tracking_api.repository import InMemoryOrderRepository
from tracking_api.services import OrderService


repository = InMemoryOrderRepository()


def get_repository():
    return repository


def get_order_service(
    repo: InMemoryOrderRepository = Depends(get_repository)
):
    return OrderService(repo)


def verify_api_key(x_api_key: str | None = Header(default=None)):
    allowed_keys = [
        key.strip()
        for key in settings.API_KEYS.split(",")
        if key.strip()
    ]

    if not x_api_key or x_api_key not in allowed_keys:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API Key"
        )

    return x_api_key


def get_http_client(request: Request):
    return request.app.state.http_client
