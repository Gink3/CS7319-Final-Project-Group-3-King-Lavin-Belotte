"""Inventory repository for database access - Query layer."""

import sqlite3
import os
from typing import List, Optional
from pathlib import Path

from ..models.inventory_model import InventoryItem, InventoryAdjustment, StockAlert


class InventoryRepository:
    """Repository for inventory data access - Query layer."""

    def __init__(self, db_path: Optional[str] = None):
        """Initialize repository with database path."""
        if db_path is None:
            # Default to inventory.db in the repositories directory
            repo_dir = Path(__file__).parent
            db_path = str(repo_dir / "inventory.db")
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all(self) -> List[InventoryItem]:
        """Get all inventory items."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM inventory ORDER BY product_name")
        rows = cursor.fetchall()
        conn.close()

        items = []
        for row in rows:
            items.append(InventoryItem(
                id=row["id"],
                product_name=row["product_name"] or "",
                sku=str(row["sku"]) if row["sku"] else "",
                product_desc=row["product_desc"],
                category=row["category"],
                unit_price=float(row["unit_price"]) if row["unit_price"] else 0.0,
                vendor=row["vendor"],
                is_active=bool(row["is_active"]) if row["is_active"] is not None else True,
                loc=row["loc"],
                amt=int(row["amt"]) if row["amt"] else 0,
            ))
        return items

    def get_by_id(self, item_id: int) -> Optional[InventoryItem]:
        """Get inventory item by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM inventory WHERE id = ?", (item_id,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        return InventoryItem(
            id=row["id"],
            product_name=row["product_name"] or "",
            sku=str(row["sku"]) if row["sku"] else "",
            product_desc=row["product_desc"],
            category=row["category"],
            unit_price=float(row["unit_price"]) if row["unit_price"] else 0.0,
            vendor=row["vendor"],
            is_active=bool(row["is_active"]) if row["is_active"] is not None else True,
            loc=row["loc"],
            amt=int(row["amt"]) if row["amt"] else 0,
        )

    def get_by_sku(self, sku: str) -> Optional[InventoryItem]:
        """Get inventory item by SKU."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM inventory WHERE sku = ?", (sku,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        return InventoryItem(
            id=row["id"],
            product_name=row["product_name"] or "",
            sku=str(row["sku"]) if row["sku"] else "",
            product_desc=row["product_desc"],
            category=row["category"],
            unit_price=float(row["unit_price"]) if row["unit_price"] else 0.0,
            vendor=row["vendor"],
            is_active=bool(row["is_active"]) if row["is_active"] is not None else True,
            loc=row["loc"],
            amt=int(row["amt"]) if row["amt"] else 0,
        )

    def create(self, item: InventoryItem) -> InventoryItem:
        """Create a new inventory item."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO inventory (product_name, sku, product_desc, category, 
                                 unit_price, vendor, is_active, loc, amt)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item.product_name,
            item.sku,
            item.product_desc,
            item.category,
            item.unit_price,
            item.vendor,
            1 if item.is_active else 0,
            item.loc,
            item.amt,
        ))

        conn.commit()
        item_id = cursor.lastrowid
        conn.close()

        item.id = item_id
        return item

    def update(self, item_id: int, item: InventoryItem) -> Optional[InventoryItem]:
        """Update an existing inventory item."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE inventory 
            SET product_name = ?, sku = ?, product_desc = ?, category = ?,
                unit_price = ?, vendor = ?, is_active = ?, loc = ?, amt = ?
            WHERE id = ?
        """, (
            item.product_name,
            item.sku,
            item.product_desc,
            item.category,
            item.unit_price,
            item.vendor,
            1 if item.is_active else 0,
            item.loc,
            item.amt,
            item_id,
        ))

        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        if not updated:
            return None

        return self.get_by_id(item_id)

    def delete(self, item_id: int) -> bool:
        """Delete an inventory item."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()

        return deleted

    def adjust_quantity(self, adjustment: InventoryAdjustment) -> Optional[InventoryItem]:
        """Adjust inventory quantity."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Get current inventory
        cursor.execute("SELECT amt FROM inventory WHERE sku = ?", (adjustment.sku,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return None

        current_quantity = int(row["amt"]) if row["amt"] else 0
        new_quantity = current_quantity + adjustment.delta

        if new_quantity < 0:
            conn.close()
            raise ValueError(f"Insufficient stock. Current: {current_quantity}, Adjustment: {adjustment.delta}")

        # Update quantity
        cursor.execute(
            "UPDATE inventory SET amt = ? WHERE sku = ?",
            (new_quantity, adjustment.sku)
        )

        conn.commit()
        conn.close()

        return self.get_by_sku(adjustment.sku)

    def get_stock_alerts(self, threshold: int = 10) -> List[StockAlert]:
        """Get stock alerts for low stock items."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT sku, amt, product_name
            FROM inventory
            WHERE amt <= ? AND is_active = 1
            ORDER BY amt ASC
        """, (threshold,))

        rows = cursor.fetchall()
        conn.close()

        alerts = []
        for row in rows:
            sku = str(row["sku"]) if row["sku"] else ""
            quantity = int(row["amt"]) if row["amt"] else 0
            product_name = row["product_name"] or "Unknown"

            if quantity <= 0:
                level = "critical"
                message = f"Out of stock: {product_name} (SKU: {sku})"
            elif quantity <= threshold:
                level = "warning"
                message = f"Low stock: {product_name} (SKU: {sku}) - only {quantity} remaining"
            else:
                level = "info"
                message = f"Stock below reorder point: {product_name} (SKU: {sku})"

            alerts.append(StockAlert(
                sku=sku,
                message=message,
                level=level,
                current_quantity=quantity,
                reorder_point=threshold,
            ))

        return alerts

