"""Inventory models for Business Logic Layer."""

from pydantic import BaseModel, field_validator
from datetime import datetime
from typing import Optional, Union

from api.features.product.product_model import Product


class InventoryItem(BaseModel):
    """Inventory item model."""

    id: Optional[int] = None
    product: Product
    quantity_on_hand: int = 0
    quantity_reserved: int = 0
    location: str = ""
    batch_number: Optional[str] = None
    expiration_date: Optional[datetime] = None
    reorder_point: int = 0

    class Config:
        from_attributes = True

    @property
    def available_quantity(self) -> int:
        """Calculate available quantity."""
        return max(self.quantity_on_hand - self.quantity_reserved, 0)

    @property
    def total_value(self) -> float:
        """Calculate total inventory value for this item (quantity * unit_price)."""
        return float(self.quantity_on_hand * self.product.unit_price)


class InventoryAdjustment(BaseModel):
    """Inventory adjustment model."""

    sku: str
    delta: int
    reason: str
    performed_by: str
    performed_at: datetime  # Pydantic v2 automatically parses ISO datetime strings

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        from_attributes = True


class StockAlert(BaseModel):
    """Stock alert model."""

    sku: str
    message: str
    level: str  # "info", "warning", "critical"
    current_quantity: int
    reorder_point: int

