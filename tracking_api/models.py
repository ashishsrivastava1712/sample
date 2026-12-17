
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Address(BaseModel):
    line1: str = Field(min_length=3, max_length=120)
    city: str = Field(min_length=2)
    pincode: str = Field(pattern=r"^[1-9][0-9]{5}$")


class OrderItem(BaseModel):
    sku: str
    qty: int = Field(gt=0, le=20)
    unit_price: Decimal = Field(gt=0, decimal_places=2)


class OrderCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=60)
    phone: str = Field(pattern=r"^[6-9][0-9]{9}$")
    address: Address
    items: list[OrderItem] = Field(min_length=1)
    payment_mode: Literal["PREPAID", "COD"]
    cod_amount: Decimal | None = None

    @model_validator(mode="after")
    def validate_payment(self):
        total = sum(
            (item.qty * item.unit_price for item in self.items),
            Decimal("0.00")
        )

        if self.payment_mode == "COD":
            if self.cod_amount is None:
                raise ValueError("COD amount is required")

            if self.cod_amount != total:
                raise ValueError("COD amount must equal order total")

        elif self.cod_amount is not None:
            raise ValueError("PREPAID orders cannot have COD amount")

        return self


class OrderResponse(BaseModel):
    order_id: str
    status: Literal["CREATED", "CANCELLED"]
    total: Decimal


class TrackingResult(BaseModel):
    courier: str
    status: str
    last_update: str


class TrackingError(BaseModel):
    courier: str
    reason: str


class TrackingResponse(BaseModel):
    order_id: str
    results: list[TrackingResult]
    errors: list[TrackingError]
    partial: bool
# M6: Courier Tracking Models

class TrackingResult(BaseModel):
    courier: str
    status: str
    last_update: str


class TrackingError(BaseModel):
    courier: str
    reason: str


class TrackingResponse(BaseModel):
    order_id: str
    results: list[TrackingResult]
    errors: list[TrackingError]
    partial: bool