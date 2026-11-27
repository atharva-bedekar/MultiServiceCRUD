"""Smoke tests: CRUD lifecycle, validation, inter-service checks, probes."""
import importlib

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient


def load(name: str):
    """Import a service with a fresh in-memory store (each module caches one)."""
    module = importlib.reload(importlib.import_module(f"app.{name}"))
    return module, TestClient(module.app)


def test_users_crud_lifecycle():
    _, client = load("users")

    created = client.post("/users", json={"name": "Ada", "email": "ada@example.com"})
    assert created.status_code == 201
    user = created.json()
    assert user["id"] and user["role"] == "customer"

    assert client.get(f"/users/{user['id']}").json()["name"] == "Ada"
    assert client.get("/users").json() == [user]

    patched = client.patch(f"/users/{user['id']}", json={"role": "admin"})
    assert patched.status_code == 200
    assert patched.json()["role"] == "admin"
    assert patched.json()["name"] == "Ada"

    assert client.delete(f"/users/{user['id']}").status_code == 204
    assert client.get(f"/users/{user['id']}").status_code == 404


def test_users_reject_bad_email():
    _, client = load("users")
    assert client.post("/users", json={"name": "Ada", "email": "nope"}).status_code == 422


def test_products_reject_negative_price():
    _, client = load("products")
    assert client.post("/products", json={"name": "Widget", "price": -1}).status_code == 422


def test_order_snapshots_product_price(monkeypatch):
    orders, client = load("orders")
    calls = []

    def fake_fetch(base_url, path):
        calls.append(path)
        if path.startswith("/products/"):
            return {"id": "p1", "price": 9.99}
        return {"id": "u1"}

    monkeypatch.setattr(orders, "fetch_json", fake_fetch)
    response = client.post("/orders", json={"user_id": "u1", "product_id": "p1", "quantity": 3})
    assert response.status_code == 201
    order = response.json()
    assert order["unit_price"] == 9.99
    assert order["total"] == 29.97
    assert order["status"] == "pending"
    assert calls == ["/users/u1", "/products/p1"]


def test_order_rejects_unknown_upstream(monkeypatch):
    orders, client = load("orders")

    def missing(base_url, path):
        raise HTTPException(404, "not found")

    monkeypatch.setattr(orders, "fetch_json", missing)
    assert client.post("/orders", json={"user_id": "nope", "product_id": "p1"}).status_code == 404


def test_payment_requires_existing_order(monkeypatch):
    payments, client = load("payments")
    monkeypatch.setattr(payments, "fetch_json", lambda base, path: {"id": "o1", "total": 29.97})

    created = client.post("/payments", json={"order_id": "o1", "amount": 29.97})
    assert created.status_code == 201
    assert created.json()["status"] == "pending"


def test_web_serves_the_page():
    _, client = load("web")
    response = client.get("/")
    assert response.status_code == 200
    assert "MultiService CRUD" in response.text


def test_web_proxies_to_the_right_backend(monkeypatch):
    web, client = load("web")
    seen = {}

    class FakeResponse:
        status_code = 200
        content = b'{"ok": true}'
        headers = {"content-type": "application/json"}

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def request(self, method, url, content=None, headers=None):
            seen.update(method=method, url=url, content=content)
            return FakeResponse()

    monkeypatch.setattr(web.httpx, "AsyncClient", FakeClient)
    response = client.post("/orders/abc", content=b'{"quantity": 2}')
    assert response.status_code == 200
    assert response.json() == {"ok": True}
    assert seen["method"] == "POST"
    assert seen["url"] == "http://localhost:8003/orders/abc"


def test_web_rejects_unknown_service():
    _, client = load("web")
    assert client.get("/nope").status_code == 404


@pytest.mark.parametrize(
    "name", ["web", "users", "products", "orders", "payments", "notifications"]
)
def test_probes(name):
    _, client = load(name)
    assert client.get("/healthz").status_code == 200
    assert client.get("/readyz").status_code == 200
