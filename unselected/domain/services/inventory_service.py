"""Inventory service with business logic - Inventory Manager and Low Stock Check."""

from typing import List, Optional
from datetime import datetime

from ..repositories.inventory_repository import InventoryRepository
from ..models.inventory_model import InventoryItem, InventoryAdjustment, StockAlert


class InventoryService:
    """Service for inventory business logic - Inventory Manager."""

    def __init__(self, repository: Optional[InventoryRepository] = None):
        """Initialize service with repository."""
        self.repository = repository or InventoryRepository()

    def get_inventory(self) -> List[InventoryItem]:
        """Get all inventory items."""
        return self.repository.get_all()

    def get_inventory_by_id(self, item_id: int) -> InventoryItem:
        """Get inventory item by ID."""
        item = self.repository.get_by_id(item_id)
        if not item:
            raise ValueError(f"Inventory item with ID '{item_id}' not found")
        return item

    def get_inventory_by_sku(self, sku: str) -> InventoryItem:
        """Get inventory item by SKU."""
        item = self.repository.get_by_sku(sku)
        if not item:
            raise ValueError(f"Inventory item with SKU '{sku}' not found")
        return item

    def create_inventory_item(self, item: InventoryItem) -> InventoryItem:
        """Create a new inventory item."""
        # Business logic: Validate required fields
        if not item.product_name:
            raise ValueError("Product name is required")
        if not item.sku:
            raise ValueError("SKU is required")
        if item.unit_price < 0:
            raise ValueError("Unit price cannot be negative")
        if item.amt < 0:
            raise ValueError("Amount cannot be negative")

        # Business logic: Check if SKU already exists
        existing = self.repository.get_by_sku(item.sku)
        if existing:
            raise ValueError(f"Inventory item with SKU '{item.sku}' already exists")

        return self.repository.create(item)

    def update_inventory_item(self, item_id: int, item: InventoryItem) -> InventoryItem:
        """Update an existing inventory item."""
        # Business logic: Validate item exists
        existing = self.repository.get_by_id(item_id)
        if not existing:
            raise ValueError(f"Inventory item with ID '{item_id}' not found")

        # Business logic: Validate required fields
        if not item.product_name:
            raise ValueError("Product name is required")
        if not item.sku:
            raise ValueError("SKU is required")
        if item.unit_price < 0:
            raise ValueError("Unit price cannot be negative")
        if item.amt < 0:
            raise ValueError("Amount cannot be negative")

        # Business logic: Check if SKU is being changed and conflicts with another item
        if item.sku != existing.sku:
            sku_conflict = self.repository.get_by_sku(item.sku)
            if sku_conflict and sku_conflict.id != item_id:
                raise ValueError(f"Inventory item with SKU '{item.sku}' already exists")

        updated = self.repository.update(item_id, item)
        if not updated:
            raise ValueError(f"Failed to update inventory item with ID '{item_id}'")

        return updated

    def delete_inventory_item(self, item_id: int) -> bool:
        """Delete an inventory item."""
        # Business logic: Validate item exists
        existing = self.repository.get_by_id(item_id)
        if not existing:
            raise ValueError(f"Inventory item with ID '{item_id}' not found")

        return self.repository.delete(item_id)

    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryItem:
        """Adjust inventory quantity - Inventory Manager logic."""
        # Business logic: Validate SKU exists
        existing = self.repository.get_by_sku(adjustment.sku)
        if not existing:
            raise ValueError(f"Inventory item with SKU '{adjustment.sku}' not found")

        # Business logic: Validate adjustment doesn't result in negative stock
        current_quantity = existing.amt
        new_quantity = current_quantity + adjustment.delta
        if new_quantity < 0:
            raise ValueError(
                f"Insufficient stock. Current: {current_quantity}, "
                f"Adjustment: {adjustment.delta}"
            )

        # Perform adjustment
        updated_item = self.repository.adjust_quantity(adjustment)
        if not updated_item:
            raise RuntimeError("Failed to adjust inventory")

        # Business logic: Check for low stock after adjustment
        self._check_low_stock(updated_item)

        return updated_item

    def get_stock_alerts(self, threshold: int = 10) -> List[StockAlert]:
        """Get stock alerts - Low Stock Check."""
        return self.repository.get_stock_alerts(threshold)

    def _check_low_stock(self, item: InventoryItem) -> None:
        """Check if item is low stock and could create alert if needed."""
        # This could trigger notifications, but for now we just check
        # The alerts are retrieved via get_stock_alerts()
        if item.amt <= 10:
            # Item is low stock - this could trigger a notification
            pass

