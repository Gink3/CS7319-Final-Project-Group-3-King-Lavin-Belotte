"""Order models for Business Logic Layer."""

from pydantic import BaseModel
from datetime import datetime
from typing import List, Optional
from enum import Enum


class OrderType(str, Enum):
    """Order type enumeration."""

    PURCHASE = "purchase"
    SALES = "sales"


class OrderStatus(str, Enum):
    """Order status enumeration."""

    DRAFT = "draft"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"


class PaymentStatus(str, Enum):
    """Payment status enumeration."""

    UNPAID = "unpaid"
    PAID = "paid"
    PARTIAL = "partial"
    REFUNDED = "refunded"


class OrderLine(BaseModel):
    """Order line item model."""

    sku: str
    quantity: int
    unit_price: float

    class Config:
        from_attributes = True


class Order(BaseModel):
    """Order model."""

    id: Optional[int] = None
    order_id: str
    type: OrderType
    status: OrderStatus = OrderStatus.DRAFT
    payment_status: PaymentStatus = PaymentStatus.UNPAID
    placed_at: datetime
    counterparty: str = ""
    lines: List[OrderLine] = []
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None

    class Config:
        from_attributes = True

    @property
    def total_amount(self) -> float:
        """Calculate total order amount."""
        return sum(line.quantity * line.unit_price for line in self.lines)


class OrderCreate(BaseModel):
    """Order creation model."""

    order_id: str
    type: str
    status: str = "draft"
    payment_status: str = "unpaid"
    placed_at: str  # ISO format
    counterparty: str = ""
    lines: List[dict] = []


class OrderStatusUpdate(BaseModel):
    """Order status update model."""

    status: str

