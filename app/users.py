"""Users service: people who place orders."""
from pydantic import BaseModel, EmailStr, Field

from .common import Store, crud_router, new_app

store = Store("users")


class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    role: str = Field(default="customer", pattern="^(customer|admin)$")


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    role: str | None = Field(default=None, pattern="^(customer|admin)$")


app = new_app("Users service")
app.include_router(crud_router(store, UserCreate, UserUpdate))
