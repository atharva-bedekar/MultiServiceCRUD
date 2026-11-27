"""Payments service: a payment against an existing order."""
import os

from pydantic import BaseModel, Field

from .common import Store, crud_router, fetch_json, new_app

ORDERS_URL = os.getenv("ORDERS_URL", "http://localhost:8003")

store = Store("payments")


class PaymentCreate(BaseModel):
    order_id: str = Field(min_length=1)
    amount: float = Field(gt=0)
    method: str = Field(default="card", pattern="^(card|upi|bank_transfer)$")


class PaymentUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(pending|captured|failed|refunded)$")


def build_payment(data: dict) -> dict:
    fetch_json(ORDERS_URL, f"/orders/{data['order_id']}")
    return {**data, "status": "pending"}


app = new_app("Payments service")
app.include_router(crud_router(store, PaymentCreate, PaymentUpdate, prepare=build_payment))
