from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List


class OrderType(Enum):
    PURCHASE = "purchase"
    SALES = "sales"


class OrderStatus(Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    FULFILLED = "fulfilled"
    CANCELLED = "cancelled"


class PaymentStatus(Enum):
    UNPAID = "unpaid"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"


@dataclass(slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price: float

    @property
    def line_total(self) -> float:
        return self.quantity * self.unit_price


@dataclass(slots=True)
class Order:
    order_id: str
    type: OrderType
    status: OrderStatus
    payment_status: PaymentStatus
    placed_at: datetime
    counterparty: str
    lines: List[OrderLine] = field(default_factory=list)

    @property
    def total_amount(self) -> float:
        return sum(line.line_total for line in self.lines)

