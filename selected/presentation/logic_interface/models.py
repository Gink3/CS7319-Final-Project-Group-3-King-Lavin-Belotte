"""Pydantic models for request/response validation."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


# Product models
class ProductBase(BaseModel):
    sku: str
    name: str
    description: str = ""
    category: str = ""
    unit_price: float = 0.0
    vendor: str = ""
    is_active: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(ProductBase):
    pass


class ProductResponse(ProductBase):
    pass


# Inventory models
class ProductInInventory(BaseModel):
    sku: str
    name: str
    description: str = ""
    category: str = ""
    unit_price: float = 0.0
    vendor: str = ""
    is_active: bool = True


class InventoryItemResponse(BaseModel):
    product: ProductInInventory
    quantity_on_hand: int
    quantity_reserved: int
    location: str
    batch_number: Optional[str] = None
    expiration_date: Optional[str] = None


class InventoryAdjustmentRequest(BaseModel):
    sku: str
    delta: int
    reason: str
    performed_by: str
    performed_at: str  # ISO format datetime


class StockAlertResponse(BaseModel):
    sku: str
    message: str
    level: str  # "info", "warning", "critical"
    current_quantity: int
    reorder_point: int


# Order models
class OrderLineRequest(BaseModel):
    sku: str
    quantity: int
    unit_price: float


class OrderLineResponse(BaseModel):
    sku: str
    quantity: int
    unit_price: float


class OrderCreate(BaseModel):
    order_id: str
    type: str  # "purchase" or "sales"
    status: str = "draft"
    payment_status: str = "unpaid"
    placed_at: str  # ISO format datetime
    counterparty: str
    lines: List[OrderLineRequest] = Field(default_factory=list)


class OrderResponse(BaseModel):
    order_id: str
    type: str
    status: str
    payment_status: str
    placed_at: str
    counterparty: str
    lines: List[OrderLineResponse] = Field(default_factory=list)


class OrderStatusUpdate(BaseModel):
    status: str


# User models
class UserResponse(BaseModel):
    user_id: str
    name: str
    email: str
    role: str
    permissions: List[str] = Field(default_factory=list)
    is_active: bool = True


# Notification models
class NotificationResponse(BaseModel):
    notification_id: str
    notification_type: str
    title: str
    body: str
    created_at: str  # ISO format datetime
    read: bool = False


# Reports models
class DashboardMetricsResponse(BaseModel):
    total_products: int = 0
    total_inventory_value: float = 0.0
    low_stock_items: int = 0
    pending_orders: int = 0
    recent_activity: List[dict] = Field(default_factory=list)
    sales_trends: dict = Field(default_factory=dict)
    inventory_trends: dict = Field(default_factory=dict)


class ZoneResponse(BaseModel):
    zone_id: str
    name: str
    location: str
    capacity: int = 0
    current_occupancy: int = 0
    products: List[str] = Field(default_factory=list)


class FloorMapResponse(BaseModel):
    zones: List[ZoneResponse] = Field(default_factory=list)
    layout: dict = Field(default_factory=dict)

