from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional


@dataclass(slots=True)
class Product:
    sku: str
    name: str
    description: str
    category: str
    unit_price: float
    vendor: str
    is_active: bool = True


@dataclass(slots=True)
class InventoryItem:
    product: Product
    quantity_on_hand: int
    quantity_reserved: int
    location: str
    batch_number: Optional[str] = None
    expiration_date: Optional[datetime] = None

    @property
    def available_quantity(self) -> int:
        return max(self.quantity_on_hand - self.quantity_reserved, 0)


@dataclass(slots=True)
class InventoryAdjustment:
    sku: str
    delta: int
    reason: str
    performed_by: str
    performed_at: datetime


class StockAlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass(slots=True)
class StockAlert:
    sku: str
    message: str
    level: StockAlertLevel
    current_quantity: int
    reorder_point: int

