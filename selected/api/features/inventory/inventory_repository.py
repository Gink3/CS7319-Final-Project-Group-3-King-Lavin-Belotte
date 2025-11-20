"""Inventory repository for database access."""

import sqlite3
from datetime import datetime
from typing import List, Optional

from api.core.database import DatabaseConnection
from api.features.product.product_repository import ProductRepository
from .inventory_model import InventoryItem, InventoryAdjustment, StockAlert


class InventoryRepository:
    """Repository for inventory data access."""

    @staticmethod
    def get_connection() -> sqlite3.Connection:
        """Get database connection."""
        return DatabaseConnection.get_instance().get_connection()

    @staticmethod
    def get_all() -> List[InventoryItem]:
        """Get all inventory items."""
        conn = InventoryRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT i.id, i.sku, i.location, i.quantity_on_hand, i.quantity_reserved, 
                   i.batch_number, i.expiration_date, i.reorder_point,
                   p.product_name, p.product_desc, p.category, p.unit_price, p.vendor, p.is_active
            FROM inventory i
            LEFT JOIN products p ON i.sku = p.sku
            ORDER BY i.sku
        """)

        rows = cursor.fetchall()
        conn.close()

        items = []
        for row in rows:
            from api.features.product.product_model import Product

            # Column indices: 0=i.id, 1=i.sku, 2=i.location, 3=i.quantity_on_hand, 4=i.quantity_reserved,
            # 5=i.batch_number, 6=i.expiration_date, 7=i.reorder_point,
            # 8=p.product_name, 9=p.product_desc, 10=p.category, 11=p.unit_price, 12=p.vendor, 13=p.is_active
            product = Product(
                sku=row[1] or "",
                name=row[8] or "",  # p.product_name
                description=row[9] or "",  # p.product_desc
                category=row[10] or "",  # p.category
                unit_price=float(row[11]) if row[11] is not None else 0.0,  # p.unit_price
                vendor=row[12] or "",  # p.vendor
                is_active=bool(row[13]) if row[13] is not None else True,  # p.is_active
            )

            expiration = None
            if row[6]:
                try:
                    expiration = datetime.fromisoformat(row[6].replace("Z", "+00:00"))
                except:
                    pass

            items.append(InventoryItem(
                id=row[0],
                product=product,
                quantity_on_hand=row[3] or 0,
                quantity_reserved=row[4] or 0,
                location=row[2] or "",
                batch_number=row[5],
                expiration_date=expiration,
                reorder_point=row[7] or 0,  # i.reorder_point
            ))
        return items

    @staticmethod
    def get_by_sku(sku: str) -> Optional[InventoryItem]:
        """Get inventory item by SKU."""
        conn = InventoryRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT i.id, i.sku, i.location, i.quantity_on_hand, i.quantity_reserved, 
                   i.batch_number, i.expiration_date, i.reorder_point,
                   p.product_name, p.product_desc, p.category, p.unit_price, p.vendor, p.is_active
            FROM inventory i
            LEFT JOIN products p ON i.sku = p.sku
            WHERE i.sku = ?
        """, (sku,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        from api.features.product.product_model import Product

        # Column indices: 0=i.id, 1=i.sku, 2=i.location, 3=i.quantity_on_hand, 4=i.quantity_reserved,
        # 5=i.batch_number, 6=i.expiration_date, 7=i.reorder_point,
        # 8=p.product_name, 9=p.product_desc, 10=p.category, 11=p.unit_price, 12=p.vendor, 13=p.is_active
        product = Product(
            sku=row[1] or "",
            name=row[8] or "",  # p.product_name
            description=row[9] or "",  # p.product_desc
            category=row[10] or "",  # p.category
            unit_price=float(row[11]) if row[11] is not None else 0.0,  # p.unit_price
            vendor=row[12] or "",  # p.vendor
            is_active=bool(row[13]) if row[13] is not None else True,  # p.is_active
        )

        expiration = None
        if row[6]:
            try:
                expiration = datetime.fromisoformat(row[6].replace("Z", "+00:00"))
            except:
                pass

        return InventoryItem(
            id=row[0],
            product=product,
            quantity_on_hand=row[3] or 0,
            quantity_reserved=row[4] or 0,
            location=row[2] or "",
            batch_number=row[5],
            expiration_date=expiration,
            reorder_point=row[7] or 0,  # i.reorder_point
        )

    @staticmethod
    def adjust(adjustment: InventoryAdjustment) -> Optional[InventoryItem]:
        """Adjust inventory quantity."""
        conn = InventoryRepository.get_connection()
        cursor = conn.cursor()

        # Get current inventory
        cursor.execute("SELECT quantity_on_hand FROM inventory WHERE sku = ?", (adjustment.sku,))
        row = cursor.fetchone()

        if not row:
            # Create inventory record if it doesn't exist
            cursor.execute(
                """INSERT INTO inventory (sku, quantity_on_hand, location)
                   VALUES (?, ?, ?)""",
                (adjustment.sku, adjustment.delta, ""),
            )
            new_quantity = adjustment.delta
        else:
            new_quantity = (row[0] or 0) + adjustment.delta
            cursor.execute(
                """UPDATE inventory 
                   SET quantity_on_hand = ?, updated_at = CURRENT_TIMESTAMP
                   WHERE sku = ?""",
                (new_quantity, adjustment.sku),
            )

        # Record the adjustment event
        cursor.execute(
            """INSERT INTO inventory_events (sku, delta, reason, performed_by, performed_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                adjustment.sku,
                adjustment.delta,
                adjustment.reason,
                adjustment.performed_by,
                adjustment.performed_at.isoformat(),
            ),
        )

        conn.commit()
        conn.close()

        return InventoryRepository.get_by_sku(adjustment.sku)

    @staticmethod
    def get_stock_alerts(threshold: int = 10) -> List[StockAlert]:
        """Get stock alerts for low stock items."""
        conn = InventoryRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT sku, quantity_on_hand, reorder_point
            FROM inventory
            WHERE quantity_on_hand <= ?
            ORDER BY quantity_on_hand ASC
        """, (threshold,))

        rows = cursor.fetchall()
        conn.close()

        alerts = []
        for row in rows:
            sku, quantity, reorder_point = row
            if quantity <= 0:
                level = "critical"
                message = f"Out of stock: {sku}"
            elif quantity <= threshold:
                level = "warning"
                message = f"Low stock: {sku} (only {quantity} remaining)"
            else:
                level = "info"
                message = f"Stock below reorder point: {sku}"

            alerts.append(StockAlert(
                sku=sku or "",
                message=message,
                level=level,
                current_quantity=quantity or 0,
                reorder_point=reorder_point or 0,
            ))

        return alerts

