
import asyncio
import os
import random

from fastapi import FastAPI, HTTPException


app = FastAPI(title="Fake Courier Server")


COURIER_NAME = os.getenv("COURIER_NAME", "swiftkart")

DELAY_SECONDS = float(
    os.getenv("COURIER_DELAY_SECONDS", "0.6")
)

FAILURE_RATE = float(
    os.getenv("COURIER_FAILURE_RATE", "0.0")
)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "courier": COURIER_NAME
    }


@app.get("/tracking/{order_id}")
async def tracking(order_id: str):

    await asyncio.sleep(DELAY_SECONDS)

    if random.random() < FAILURE_RATE:
        raise HTTPException(
            status_code=503,
            detail=f"{COURIER_NAME} temporarily unavailable"
        )

    return {
        "status": "IN_TRANSIT",
        "last_update": "2026-12-17T10:30:00Z",
        "awb": f"{COURIER_NAME.upper()}-{order_id}"
    }
