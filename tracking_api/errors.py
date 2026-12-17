
import logging
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


logger = logging.getLogger(__name__)


class OrderNotFound(Exception):
    def __init__(self, order_id: str):
        self.order_id = order_id
        super().__init__(f"Order {order_id} not found")


class InvalidOrderState(Exception):
    def __init__(self, message: str):
        super().__init__(message)


def get_request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)

    if not request_id:
        request_id = f"req-{uuid4().hex[:6]}"
        request.state.request_id = request_id

    return request_id


def create_error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: list | None = None
):
    error = {
        "code": code,
        "message": message,
        "request_id": get_request_id(request)
    }

    if details is not None:
        error["details"] = details

    return JSONResponse(
        status_code=status_code,
        content={"error": error},
        headers={"X-Request-ID": error["request_id"]}
    )


def register_exception_handlers(app: FastAPI):

    @app.exception_handler(OrderNotFound)
    async def order_not_found_handler(
        request: Request,
        exc: OrderNotFound
    ):
        return create_error_response(
            request=request,
            status_code=404,
            code="ORDER_NOT_FOUND",
            message=str(exc)
        )

    @app.exception_handler(InvalidOrderState)
    async def invalid_order_state_handler(
        request: Request,
        exc: InvalidOrderState
    ):
        return create_error_response(
            request=request,
            status_code=409,
            code="INVALID_ORDER_STATE",
            message=str(exc)
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError
    ):
        details = []

        for error in exc.errors():
            field = ".".join(str(part) for part in error["loc"])

            details.append({
                "field": field,
                "issue": error["msg"]
            })

        return create_error_response(
            request=request,
            status_code=422,
            code="VALIDATION_ERROR",
            message="Request validation failed",
            details=details
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        request: Request,
        exc: StarletteHTTPException
    ):
        if exc.status_code == 401:
            code = "UNAUTHORIZED"
        elif exc.status_code == 404:
            code = "NOT_FOUND"
        elif exc.status_code == 409:
            code = "CONFLICT"
        elif exc.status_code == 422:
            code = "VALIDATION_ERROR"
        else:
            code = "HTTP_ERROR"

        return create_error_response(
            request=request,
            status_code=exc.status_code,
            code=code,
            message=str(exc.detail)
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(
        request: Request,
        exc: Exception
    ):
        logger.exception(
            "Unexpected server error. Request ID: %s",
            get_request_id(request)
        )

        return create_error_response(
            request=request,
            status_code=500,
            code="INTERNAL",
            message="Internal server error"
        )
