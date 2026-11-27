"""Web service: one HTML page plus a same-origin proxy to the other services.

The page calls /users, /orders, ... on its own origin; this service forwards them
to the right backend, so the browser never deals with CORS or 5 different hosts.
"""
import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse

from .common import new_app

BACKENDS = {
    "users": os.getenv("USERS_URL", "http://localhost:8001"),
    "products": os.getenv("PRODUCTS_URL", "http://localhost:8002"),
    "orders": os.getenv("ORDERS_URL", "http://localhost:8003"),
    "payments": os.getenv("PAYMENTS_URL", "http://localhost:8004"),
    "notifications": os.getenv("NOTIFICATIONS_URL", "http://localhost:8005"),
}

app: FastAPI = new_app("Web service")
INDEX = (Path(__file__).parent / "index.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return INDEX


@app.api_route("/{service}", methods=["GET", "POST"])
@app.api_route("/{service}/{path:path}", methods=["GET", "POST", "PATCH", "DELETE"])
async def proxy(service: str, request: Request, path: str = "") -> Response:
    base = BACKENDS.get(service)
    if base is None:
        raise HTTPException(404, f"unknown service '{service}'")
    url = f"{base}/{service}/{path}" if path else f"{base}/{service}"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            upstream = await client.request(
                request.method,
                url,
                content=await request.body(),
                headers={"content-type": request.headers.get("content-type", "application/json")},
            )
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"upstream unavailable: {url} ({exc})") from exc
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        media_type=upstream.headers.get("content-type"),
    )
