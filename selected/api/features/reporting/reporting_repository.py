"""Reporting repository for database access."""

import sqlite3
from typing import List, Dict, Any

from api.core.database import DatabaseConnection
from .reporting_model import Zone, FloorMap


class ReportingRepository:
    """Repository for reporting data access."""

    @staticmethod
    def get_connection() -> sqlite3.Connection:
        """Get database connection."""
        return DatabaseConnection.get_instance().get_connection()

    @staticmethod
    def get_dashboard_metrics() -> Dict[str, Any]:
        """Get dashboard metrics."""
        conn = ReportingRepository.get_connection()
        cursor = conn.cursor()

        # Total products
        cursor.execute("SELECT COUNT(*) FROM products WHERE is_active = 1")
        total_products = cursor.fetchone()[0] or 0

        # Total inventory value - sum of (quantity_on_hand * unit_price) for all active products
        # This ensures inventory value updates automatically when quantities or prices change
        cursor.execute("""
            SELECT COALESCE(SUM(i.quantity_on_hand * p.unit_price), 0.0)
            FROM inventory i
            INNER JOIN products p ON i.sku = p.sku
            WHERE p.is_active = 1
        """)
        total_inventory_value = float(cursor.fetchone()[0] or 0.0)

        # Low stock items
        cursor.execute("SELECT COUNT(*) FROM inventory WHERE quantity_on_hand <= 10")
        low_stock_items = cursor.fetchone()[0] or 0

        # Pending orders
        cursor.execute("SELECT COUNT(*) FROM orders WHERE status IN ('draft', 'pending')")
        pending_orders = cursor.fetchone()[0] or 0

        conn.close()

        return {
            "total_products": total_products,
            "total_inventory_value": float(total_inventory_value),
            "inventory_value": float(total_inventory_value),  # Alias for dashboard compatibility
            "low_stock_items": low_stock_items,
            "pending_orders": pending_orders,
            "open_orders": pending_orders,  # Alias for dashboard compatibility
            "recent_activity": [],
            "sales_trends": {},
            "inventory_trends": {},
        }

    @staticmethod
    def get_floor_map() -> FloorMap:
        """Get warehouse floor map."""
        conn = ReportingRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM warehouse_zones")
        rows = cursor.fetchall()

        zones = []
        for row in rows:
            zone_id = row[1]
            # Get products in zone
            cursor.execute("SELECT sku FROM zone_products WHERE zone_id = ?", (zone_id,))
            product_rows = cursor.fetchall()
            products = [p[0] for p in product_rows]

            zones.append(Zone(
                zone_id=zone_id,
                name=row[2] or "",
                location=row[3] or "",
                capacity=row[4] or 0,
                current_occupancy=row[5] or 0,
                products=products,
            ))

        conn.close()

        return FloorMap(zones=zones, layout={})

