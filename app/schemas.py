from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RegisterIn(BaseModel):
    business_name: str = Field(min_length=2, max_length=160)
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    currency: str = Field(default="INR", min_length=3, max_length=3)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class RefreshIn(BaseModel):
    refresh_token: str


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    sku: str = Field(min_length=1, max_length=64)
    description: str | None = None
    unit: Literal["piece", "kg", "g", "tonne", "litre", "ml", "metre", "cm", "dozen", "pack", "box"] = "piece"
    cost_price: int = Field(ge=0, description="Cost per unit in the business currency's minor unit")
    selling_price: int = Field(ge=0, description="Selling price per unit in the business currency's minor unit")
    quantity_on_hand: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=3)
    reorder_level: Decimal = Field(default=Decimal("0"), ge=0, max_digits=14, decimal_places=3)


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    description: str | None = None
    unit: Literal["piece", "kg", "g", "tonne", "litre", "ml", "metre", "cm", "dozen", "pack", "box"] | None = None
    cost_price: int | None = Field(default=None, ge=0)
    selling_price: int | None = Field(default=None, ge=0)
    reorder_level: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=3)
    is_active: bool | None = None


class ProductOut(ORMModel):
    id: str
    name: str
    sku: str
    description: str | None
    unit: str
    cost_price: int
    selling_price: int
    quantity_on_hand: Decimal
    reorder_level: Decimal
    is_active: bool
    created_at: datetime


class StockAdjustment(BaseModel):
    quantity_delta: Decimal = Field(ne=0, max_digits=14, decimal_places=3)
    reason: Literal["restock", "correction", "damage", "return"]
    note: str | None = None


class StockMovementOut(ORMModel):
    id: str
    product_id: str
    quantity_delta: Decimal
    reason: str
    reference: str | None
    note: str | None
    created_by: str
    created_at: datetime


class InvoiceLineIn(BaseModel):
    product_id: str
    quantity: Decimal = Field(gt=0, max_digits=14, decimal_places=3)
    unit_price: int | None = Field(default=None, ge=0)


class InvoiceCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=160)
    customer_email: EmailStr | None = None
    tax_total: int = Field(default=0, ge=0)
    lines: list[InvoiceLineIn] = Field(min_length=1, max_length=100)


class InvoiceLineOut(ORMModel):
    id: str
    product_id: str
    description: str
    unit: str | None
    quantity: Decimal
    unit_price: int
    line_total: int


class InvoiceOut(ORMModel):
    id: str
    number: str
    customer_name: str
    customer_email: str | None
    status: str
    subtotal: int
    tax_total: int
    total: int
    issued_at: datetime
    lines: list[InvoiceLineOut]


class DashboardItem(BaseModel):
    product_id: str
    name: str
    unit: str | None
    quantity_sold: Decimal
    sales_total: int
    profit: int | None
    profit_complete: bool


class SalesDashboard(BaseModel):
    period: Literal["today", "7d", "15d", "1m"]
    start_date: date
    end_date: date
    timezone: str
    currency: str
    products_sold: int
    sales_total: int
    profit: int | None
    profit_complete: bool
    items: list[DashboardItem]
    most_sold_items: list[DashboardItem]


class StaffCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    job_title: str = Field(min_length=1, max_length=120)
    start_date: date | None = None


class StaffUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=160)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    job_title: str | None = Field(default=None, min_length=1, max_length=120)
    employment_status: Literal["active", "inactive", "on_leave"] | None = None
    start_date: date | None = None


class StaffOut(ORMModel):
    id: str
    full_name: str
    email: str | None
    phone: str | None
    job_title: str
    employment_status: str
    start_date: date | None

