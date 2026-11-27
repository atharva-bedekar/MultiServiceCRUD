"""Shared plumbing: in-memory store, CRUD router, probes, upstream calls."""
import os
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

import httpx
from fastapi import APIRouter, FastAPI, HTTPException, Response


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    """Dict-backed records. Not persisted on purpose: a restart resets the data."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.records: dict[str, dict[str, Any]] = {}

    def all(self) -> list[dict[str, Any]]:
        return list(self.records.values())

    def get(self, record_id: str) -> dict[str, Any]:
        try:
            return self.records[record_id]
        except KeyError:
            raise HTTPException(404, f"{self.name} '{record_id}' not found") from None

    def create(self, data: dict[str, Any]) -> dict[str, Any]:
        record_id = data.pop("id", None) or uuid4().hex[:12]
        if record_id in self.records:
            raise HTTPException(409, f"{self.name} '{record_id}' already exists")
        record = {"id": record_id, **data, "created_at": utcnow(), "updated_at": utcnow()}
        self.records[record_id] = record
        return record

    def update(self, record_id: str, changes: dict[str, Any]) -> dict[str, Any]:
        record = self.get(record_id)
        record.update(changes)
        record["updated_at"] = utcnow()
        return record

    def delete(self, record_id: str) -> None:
        self.get(record_id)
        del self.records[record_id]


def crud_router(
    store: Store,
    create_model: type,
    update_model: type,
    prepare: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
) -> APIRouter:
    """GET/POST /<name> plus GET/PATCH/DELETE /<name>/{id}, all bound to one store.

    `prepare` runs on the POST body before it is stored (used for upstream checks).
    """
    router = APIRouter(prefix=f"/{store.name}", tags=[store.name])

    @router.get("")
    def list_records() -> list[dict[str, Any]]:
        return store.all()

    @router.post("", status_code=201)
    def create_record(payload: create_model):  # type: ignore[valid-type]
        data = payload.model_dump()
        return store.create(prepare(data) if prepare else data)

    @router.get("/{record_id}")
    def get_record(record_id: str) -> dict[str, Any]:
        return store.get(record_id)

    @router.patch("/{record_id}")
    def update_record(record_id: str, payload: update_model):  # type: ignore[valid-type]
        return store.update(record_id, payload.model_dump(exclude_unset=True))

    @router.delete("/{record_id}", status_code=204)
    def delete_record(record_id: str) -> Response:
        store.delete(record_id)
        return Response(status_code=204)

    return router


def new_app(title: str) -> FastAPI:
    app = FastAPI(title=title, version=os.getenv("APP_VERSION", "1.0.0"))

    @app.get("/healthz", tags=["ops"])
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/readyz", tags=["ops"])
    def readyz() -> dict[str, str]:
        return {"status": "ready"}

    @app.get("/info", tags=["ops"])
    def info() -> dict[str, str]:
        return {"service": os.getenv("SERVICE", title), "version": app.version}

    return app


def fetch_json(base_url: str, path: str) -> dict[str, Any]:
    """GET another service's record, mapping upstream failures onto this response."""
    url = f"{base_url.rstrip('/')}{path}"
    try:
        response = httpx.get(url, timeout=3.0)
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"upstream unavailable: {url} ({exc})") from exc
    if response.status_code == 404:
        raise HTTPException(404, f"upstream record not found: {url}")
    if response.status_code >= 400:
        raise HTTPException(502, f"upstream error {response.status_code}: {url}")
    return response.json()
