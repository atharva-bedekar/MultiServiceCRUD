"""Products service: the catalogue that orders are priced from."""
from pydantic import BaseModel, Field

from .common import Store, crud_router, new_app

store = Store("products")


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    price: float = Field(gt=0)
    stock: int = Field(default=0, ge=0)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)


app = new_app("Products service")
app.include_router(crud_router(store, ProductCreate, ProductUpdate))
