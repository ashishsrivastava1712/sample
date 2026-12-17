from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
import hashlib
import hmac

import httpx

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    FastAPI,
    Header,
    HTTPException,
    Query,
    Request,
    Response,
    status,
)
from pydantic import ValidationError

from tracking_api.models import (
    OrderCreate,
    OrderResponse,
    TrackingResponse,
)
from tracking_api.repository import InMemoryOrderRepository
from tracking_api.services import OrderService
from tracking_api.deps import (
    get_order_service,
    get_repository,
    get_http_client,
    verify_api_key,
)
from tracking_api.couriers import CourierGateway
from tracking_api.errors import register_exception_handlers
from tracking_api.config import settings
from tracking_api.webhooks import WebhookEvent


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    async with httpx.AsyncClient() as client:
        application.state.http_client = client
        yield


app = FastAPI(
    title="Unified Order Tracking API",
    version="0.1.0",
    lifespan=lifespan,
)

register_exception_handlers(app)


@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "version": "0.1.0",
    }


router = APIRouter(
    prefix="/v1",
    dependencies=[Depends(verify_api_key)],
)


@router.post(
    "/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_order(
    order: OrderCreate,
    response: Response,
    service: OrderService = Depends(get_order_service),
):
    stored_order = service.create_order(order)

    response.headers["Location"] = (
        f"/v1/orders/{stored_order.order_id}"
    )

    return OrderResponse(
        order_id=stored_order.order_id,
        status=stored_order.status,
        total=stored_order.total,
    )


@router.get(
    "/orders/{order_id}",
    response_model=OrderResponse,
)
def get_order(
    order_id: str,
    service: OrderService = Depends(get_order_service),
):
    stored_order = service.get_order(order_id)

    return OrderResponse(
        order_id=stored_order.order_id,
        status=stored_order.status,
        total=stored_order.total,
    )


@router.get(
    "/orders",
    response_model=list[OrderResponse],
)
def list_orders(
    response: Response,
    status_filter: str | None = Query(
        default=None,
        alias="status",
    ),
    limit: int = Query(default=10, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    service: OrderService = Depends(get_order_service),
):
    orders, total_count = service.list_orders(
        status=status_filter,
        limit=limit,
        offset=offset,
    )

    response.headers["X-Total-Count"] = str(total_count)

    return [
        OrderResponse(
            order_id=order.order_id,
            status=order.status,
            total=order.total,
        )
        for order in orders
    ]


@router.delete(
    "/orders/{order_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def cancel_order(
    order_id: str,
    service: OrderService = Depends(get_order_service),
):
    service.cancel_order(order_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/orders/{order_id}/tracking",
    response_model=TrackingResponse,
)
async def get_order_tracking(
    order_id: str,
    response: Response,
    repository: InMemoryOrderRepository = Depends(get_repository),
    client: httpx.AsyncClient = Depends(get_http_client),
):
    repository.get_order(order_id)

    gateway = CourierGateway(client)
    tracking_data = await gateway.get_tracking(order_id)

    response.headers["X-Partial-Result"] = str(
        tracking_data["partial"]
    ).lower()

    return TrackingResponse(
        order_id=order_id,
        **tracking_data,
    )


async def process_webhook_event(
    event: WebhookEvent,
    repository: InMemoryOrderRepository,
):
    repository.update_order_from_webhook(
        event.awb,
        event.status,
    )


@app.post(
    "/v1/webhooks/courier",
    status_code=status.HTTP_202_ACCEPTED,
)
async def receive_courier_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_signature: str | None = Header(default=None),
    repository: InMemoryOrderRepository = Depends(get_repository),
):
    raw_body = await request.body()

    if not x_signature or not x_signature.startswith("sha256="):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature",
        )

    received_signature = x_signature.removeprefix("sha256=")

    expected_signature = hmac.new(
        settings.WEBHOOK_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(
        expected_signature,
        received_signature,
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature",
        )

    try:
        event = WebhookEvent.model_validate_json(raw_body)
    except ValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=exc.errors(include_input=False),
        ) from exc

    is_new_event = repository.reserve_webhook_event(
        event.event_id
    )

    if not is_new_event:
        return {
            "accepted": True,
            "duplicate": True,
        }

    background_tasks.add_task(
        process_webhook_event,
        event,
        repository,
    )

    return {"accepted": True}


app.include_router(router)

