"""Inventory models for the microservices architecture."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class InventoryItem(BaseModel):
    """Inventory item model."""

    id: Optional[int] = None
    product_name: str
    sku: str
    product_desc: Optional[str] = None
    category: Optional[str] = None
    unit_price: float = 0.0
    vendor: Optional[str] = None
    is_active: bool = True
    loc: Optional[str] = None
    amt: int = 0  # amount/quantity

    class Config:
        from_attributes = True


class InventoryAdjustment(BaseModel):
    """Inventory adjustment model."""

    sku: str
    delta: int  # Positive to add, negative to deduct
    reason: str
    performed_by: str
    performed_at: datetime

    class Config:
        from_attributes = True


class StockAlert(BaseModel):
    """Stock alert model."""

    sku: str
    message: str
    level: str  # "info", "warning", "critical"
    current_quantity: int
    reorder_point: int = 0

