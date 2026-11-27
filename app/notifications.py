"""Notifications service: queued messages. Nothing is actually sent (no internet)."""
from pydantic import BaseModel, Field

from .common import Store, crud_router, new_app

store = Store("notifications")


class NotificationCreate(BaseModel):
    channel: str = Field(pattern="^(email|sms|webhook)$")
    recipient: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=1, max_length=2000)


class NotificationUpdate(BaseModel):
    message: str | None = Field(default=None, min_length=1, max_length=2000)
    status: str | None = Field(default=None, pattern="^(queued|sent|failed)$")


app = new_app("Notifications service")
app.include_router(
    crud_router(
        store,
        NotificationCreate,
        NotificationUpdate,
        prepare=lambda data: {**data, "status": "queued"},
    )
)
