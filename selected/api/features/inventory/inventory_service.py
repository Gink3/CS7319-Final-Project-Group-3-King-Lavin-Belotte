"""Inventory service with business logic - Inventory Manager and Low Stock Check."""

from typing import List
from datetime import datetime

from api.core.config import BusinessLogicConfig
from .inventory_repository import InventoryRepository
from .inventory_model import InventoryItem, InventoryAdjustment, StockAlert


class InventoryService:
    """Service for inventory business logic - Inventory Manager."""

    def __init__(self, config: BusinessLogicConfig = None):
        self.config = config or BusinessLogicConfig.from_env()

    def get_inventory(self) -> List[InventoryItem]:
        """Get all inventory items."""
        return InventoryRepository.get_all()

    def get_inventory_by_sku(self, sku: str) -> InventoryItem:
        """Get inventory item by SKU."""
        item = InventoryRepository.get_by_sku(sku)
        if not item:
            raise ValueError(f"Inventory item with SKU '{sku}' not found")
        return item

    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryItem:
        """Adjust inventory quantity - Inventory Manager logic."""
        # Business logic: Validate SKU exists
        from api.features.product.product_repository import ProductRepository
        product = ProductRepository.get_by_sku(adjustment.sku)
        if not product:
            raise ValueError(f"Product with SKU '{adjustment.sku}' not found")

        # Business logic: Validate adjustment doesn't result in negative stock
        current_item = InventoryRepository.get_by_sku(adjustment.sku)
        if current_item:
            new_quantity = current_item.quantity_on_hand + adjustment.delta
            if new_quantity < 0:
                raise ValueError(
                    f"Insufficient stock. Current: {current_item.quantity_on_hand}, "
                    f"Adjustment: {adjustment.delta}"
                )

        # Check if this is a new inventory item (doesn't exist yet)
        is_new_item = current_item is None

        # Perform adjustment
        updated_item = InventoryRepository.adjust(adjustment)
        if not updated_item:
            raise RuntimeError("Failed to adjust inventory")

        # Business logic: Create notification for new inventory items
        if is_new_item:
            self._create_new_item_notification(updated_item)

        # Business logic: Check for low stock after adjustment
        self._check_low_stock(updated_item)

        return updated_item

    def get_stock_alerts(self) -> List[StockAlert]:
        """Get stock alerts - Low Stock Check."""
        threshold = self.config.low_stock_threshold
        return InventoryRepository.get_stock_alerts(threshold)

    def _create_new_item_notification(self, item: InventoryItem) -> None:
        """Create a notification when a new inventory item is added."""
        from api.features.notification.notification_service import NotificationService
        notification_service = NotificationService()

        notification_service.create_new_item_notification(
            sku=item.product.sku,
            product_name=item.product.name,
            quantity=item.quantity_on_hand,
        )

    def _check_low_stock(self, item: InventoryItem) -> None:
        """Check if item is low stock and create alert if needed."""
        if item.quantity_on_hand <= self.config.low_stock_threshold:
            # Business logic: Create notification for low stock
            from api.features.notification.notification_service import NotificationService
            notification_service = NotificationService()

            level = "critical" if item.quantity_on_hand == 0 else "warning"
            notification_service.create_stock_alert(
                sku=item.product.sku,
                quantity=item.quantity_on_hand,
                level=level,
            )

