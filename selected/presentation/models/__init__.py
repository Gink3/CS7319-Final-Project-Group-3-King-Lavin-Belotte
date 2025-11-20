"""Domain models used by the presentation layer."""

from .inventory import (
    Product,
    InventoryItem,
    InventoryAdjustment,
    StockAlert,
    StockAlertLevel,
)
from .orders import Order, OrderLine, OrderStatus, OrderType, PaymentStatus
from .users import Role, UserAccount
from .notifications import NotificationMessage, NotificationType

__all__ = [
    "Product",
    "InventoryItem",
    "InventoryAdjustment",
    "StockAlert",
    "StockAlertLevel",
    "Order",
    "OrderLine",
    "OrderStatus",
    "OrderType",
    "PaymentStatus",
    "Role",
    "UserAccount",
    "NotificationMessage",
    "NotificationType",
]

