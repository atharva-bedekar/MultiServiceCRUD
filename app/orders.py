"""Orders service: checks the user and product exist, then snapshots the price."""
import os

from pydantic import BaseModel, Field

from .common import Store, crud_router, fetch_json, new_app

USERS_URL = os.getenv("USERS_URL", "http://localhost:8001")
PRODUCTS_URL = os.getenv("PRODUCTS_URL", "http://localhost:8002")

store = Store("orders")


class OrderCreate(BaseModel):
    user_id: str = Field(min_length=1)
    product_id: str = Field(min_length=1)
    quantity: int = Field(default=1, ge=1, le=1000)


class OrderUpdate(BaseModel):
    quantity: int | None = Field(default=None, ge=1, le=1000)
    status: str | None = Field(default=None, pattern="^(pending|paid|cancelled)$")


def build_order(data: dict) -> dict:
    fetch_json(USERS_URL, f"/users/{data['user_id']}")
    product = fetch_json(PRODUCTS_URL, f"/products/{data['product_id']}")
    return {
        **data,
        "unit_price": product["price"],
        "total": round(product["price"] * data["quantity"], 2),
        "status": "pending",
    }


app = new_app("Orders service")
app.include_router(crud_router(store, OrderCreate, OrderUpdate, prepare=build_order))
