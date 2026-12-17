from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class WebhookEvent(BaseModel):
    event_id: str = Field(min_length=1)
    awb: str = Field(min_length=1)
    status: Literal[
        "CREATED",
        "IN_TRANSIT",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
        "CANCELLED",
        "FAILED",
    ]
    occurred_at: datetime
