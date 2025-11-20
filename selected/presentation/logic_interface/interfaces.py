"""Interface contracts for Logic Interface Layer services.

These interfaces define the contract between Presentation Layer and Logic Interface Layer.
All communication is via in-process procedure calls, not HTTP.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Optional

from ..models import (
    InventoryAdjustment,
    InventoryItem,
    NotificationMessage,
    Order,
    Product,
    StockAlert,
    UserAccount,
)


class IProductService(ABC):
    """Interface for product management operations."""

    @abstractmethod
    def get_products(self, include_inactive: bool = False) -> List[Product]:
        """Get all products, optionally including inactive ones."""
        pass

    @abstractmethod
    def create_product(self, product: Product) -> Product:
        """Create a new product."""
        pass

    @abstractmethod
    def update_product(self, product: Product) -> Product:
        """Update an existing product."""
        pass

    @abstractmethod
    def archive_product(self, sku: str) -> None:
        """Archive/deactivate a product by SKU."""
        pass


class IInventoryService(ABC):
    """Interface for inventory management operations."""

    @abstractmethod
    def get_inventory(self) -> List[InventoryItem]:
        """Get all inventory items."""
        pass

    @abstractmethod
    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryItem:
        """Adjust inventory quantity (increase or decrease)."""
        pass

    @abstractmethod
    def get_stock_alerts(self) -> List[StockAlert]:
        """Get stock alerts (low stock, out of stock, etc.)."""
        pass


class IOrderService(ABC):
    """Interface for order management operations."""

    @abstractmethod
    def get_orders(self, order_type: Optional[str] = None) -> List[Order]:
        """Get all orders, optionally filtered by type."""
        pass

    @abstractmethod
    def create_order(self, order: Order) -> Order:
        """Create a new order."""
        pass

    @abstractmethod
    def update_order_status(self, order_id: str, status: str) -> Order:
        """Update order status."""
        pass


class IUserService(ABC):
    """Interface for user management operations."""

    @abstractmethod
    def get_users(self) -> List[UserAccount]:
        """Get all user accounts."""
        pass

    @abstractmethod
    def create_user(self, user: UserAccount) -> UserAccount:
        """Create a new user account."""
        pass

    @abstractmethod
    def delete_user(self, user_id: str) -> None:
        """Delete a user account."""
        pass


class INotificationService(ABC):
    """Interface for notification operations."""

    @abstractmethod
    def get_notifications(self) -> List[NotificationMessage]:
        """Get all notification messages."""
        pass


class IReportingService(ABC):
    """Interface for reporting and analytics operations."""

    @abstractmethod
    def get_dashboard_metrics(self) -> dict:
        """Get dashboard metrics and KPIs."""
        pass

    @abstractmethod
    def get_floor_map(self) -> dict:
        """Get warehouse floor map."""
        pass


class IApprovalService(ABC):
    """Interface for approval workflow operations."""

    @abstractmethod
    def approve_order(self, order_id: str, approved_by: str) -> Order:
        """Approve an order."""
        pass

    @abstractmethod
    def reject_order(self, order_id: str, rejected_by: str, reason: str) -> Order:
        """Reject an order."""
        pass


class IAccountingService(ABC):
    """Interface for accounting operations."""

    @abstractmethod
    def get_financial_summary(self) -> dict:
        """Get financial summary and accounting metrics."""
        pass

    @abstractmethod
    def record_transaction(self, transaction_data: dict) -> dict:
        """Record a financial transaction."""
        pass


class ILogicInterfaceServices(ABC):
    """Container interface for all Logic Interface services.
    
    This provides a single point of access to all services via dependency injection.
    """

    @property
    @abstractmethod
    def products(self) -> IProductService:
        """Product service."""
        pass

    @property
    @abstractmethod
    def inventory(self) -> IInventoryService:
        """Inventory service."""
        pass

    @property
    @abstractmethod
    def orders(self) -> IOrderService:
        """Order service."""
        pass

    @property
    @abstractmethod
    def users(self) -> IUserService:
        """User service."""
        pass

    @property
    @abstractmethod
    def notifications(self) -> INotificationService:
        """Notification service."""
        pass

    @property
    @abstractmethod
    def reporting(self) -> IReportingService:
        """Reporting service."""
        pass

    @property
    @abstractmethod
    def approvals(self) -> IApprovalService:
        """Approval service."""
        pass

    @property
    @abstractmethod
    def accounting(self) -> IAccountingService:
        """Accounting service."""
        pass

