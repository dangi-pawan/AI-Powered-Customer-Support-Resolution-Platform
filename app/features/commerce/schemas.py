from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CartItemAdd(BaseModel):
    product_id: UUID
    quantity: int = Field(default=1, ge=1, le=99)


class CartItemUpdate(BaseModel):
    quantity: int = Field(ge=1, le=99)


class CartLine(BaseModel):
    product_id: UUID
    sku: str
    name: str
    unit_price: Decimal
    currency: str
    quantity: int
    line_total: Decimal


class CartRead(BaseModel):
    items: list[CartLine]
    subtotal: Decimal
    currency: str | None


class OrderItemRead(BaseModel):
    product_id: UUID
    product_sku: str
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    id: UUID
    order_number: str
    status: str
    currency: str
    subtotal: Decimal
    total_amount: Decimal
    created_at: datetime
    items: list[OrderItemRead]

    model_config = ConfigDict(from_attributes=True)
