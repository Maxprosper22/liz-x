from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from liz_x.models import Role


class ProductIn(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    category: str = Field(min_length=2, max_length=40)
    price: int = Field(gt=0, le=5_000_000)
    stock: int = Field(ge=0, le=100_000)
    description: str = ""
    location: str | None = None


class ProductPatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    category: str | None = Field(default=None, min_length=2, max_length=40)
    price: int | None = Field(default=None, gt=0, le=5_000_000)
    stock: int | None = Field(default=None, ge=0, le=100_000)
    description: str | None = None
    location: str | None = None
    active: bool | None = None


class ServiceIn(BaseModel):
    name: str = Field(min_length=2, max_length=255)
    category: str = Field(min_length=2, max_length=40)
    price: int = Field(gt=0, le=5_000_000)
    duration_minutes: int = Field(ge=15, le=600)
    description: str = ""
    location: str | None = None


class ServicePatch(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=255)
    category: str | None = None
    price: int | None = Field(default=None, gt=0)
    duration_minutes: int | None = Field(default=None, ge=15, le=600)
    description: str | None = None
    location: str | None = None
    active: bool | None = None


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str
    password: str = Field(min_length=8, max_length=128)
    phone: str | None = None


class LoginIn(BaseModel):
    email: str
    password: str


class CartAdd(BaseModel):
    product_id: UUID | None = None
    service_id: UUID | None = None
    quantity: int = Field(default=1, ge=1, le=20)


class CartQty(BaseModel):
    quantity: int = Field(ge=0, le=20)


class CheckoutIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str
    phone: str = Field(min_length=7, max_length=40)
    note: str | None = None


class VerifyIn(BaseModel):
    reference: str = Field(min_length=4, max_length=40)


class BookIn(BaseModel):
    service_id: UUID
    staff_id: UUID | None = None
    starts_at: datetime
    name: str = Field(min_length=2, max_length=120)
    email: str
    phone: str = Field(min_length=7, max_length=40)
    notes: str | None = None


class StatusIn(BaseModel):
    status: str


class RolePatch(BaseModel):
    role: Role | None = None
    bookable: bool | None = None
    active: bool | None = None
