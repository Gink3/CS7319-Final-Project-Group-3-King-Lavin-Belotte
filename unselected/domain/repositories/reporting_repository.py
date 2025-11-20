"""Reporting repository for database access - Query layer."""

import sqlite3
import os
from typing import List, Dict, Any, Optional
from pathlib import Path

from ..models.reporting_model import Zone, FloorMap, DashboardMetrics


class ReportingRepository:
    """Repository for reporting data access - Query layer."""

    def __init__(self, db_path: Optional[str] = None):
        """Initialize repository with database path."""
        if db_path is None:
            # Default to reporting.db in the repositories directory
            repo_dir = Path(__file__).parent
            db_path = str(repo_dir / "reporting.db")
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_floor_map(self) -> FloorMap:
        """Get warehouse floor map."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM warehouse_zones")
        rows = cursor.fetchall()

        zones = []
        for row in rows:
            zone_id = row["zone_id"]
            # Get products in zone
            cursor.execute("SELECT sku FROM zone_products WHERE zone_id = ?", (zone_id,))
            product_rows = cursor.fetchall()
            products = [str(p["sku"]) for p in product_rows]

            zones.append(Zone(
                zone_id=zone_id,
                name=row["name"] or "",
                location=row["location"] or "",
                capacity=int(row["capacity"]) if row["capacity"] else 0,
                current_occupancy=int(row["current_occupancy"]) if row["current_occupancy"] else 0,
                products=products,
            ))

        conn.close()

        return FloorMap(zones=zones, layout={})

    def create_zone(self, zone: Zone) -> Zone:
        """Create a new warehouse zone."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO warehouse_zones (zone_id, name, location, capacity, current_occupancy)
            VALUES (?, ?, ?, ?, ?)
        """, (
            zone.zone_id,
            zone.name,
            zone.location,
            zone.capacity,
            zone.current_occupancy,
        ))

        conn.commit()
        conn.close()

        return zone

    def update_zone(self, zone_id: str, zone: Zone) -> Optional[Zone]:
        """Update an existing warehouse zone."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE warehouse_zones 
            SET name = ?, location = ?, capacity = ?, current_occupancy = ?
            WHERE zone_id = ?
        """, (
            zone.name,
            zone.location,
            zone.capacity,
            zone.current_occupancy,
            zone_id,
        ))

        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        if not updated:
            return None

        # Update zone products
        if zone.products:
            conn = self._get_connection()
            cursor = conn.cursor()
            # Delete existing products
            cursor.execute("DELETE FROM zone_products WHERE zone_id = ?", (zone_id,))
            # Insert new products
            for sku in zone.products:
                cursor.execute(
                    "INSERT INTO zone_products (zone_id, sku) VALUES (?, ?)",
                    (zone_id, sku)
                )
            conn.commit()
            conn.close()

        return self.get_floor_map().zones[0] if self.get_floor_map().zones else None

    def delete_zone(self, zone_id: str) -> bool:
        """Delete a warehouse zone."""
        conn = self._get_connection()
        cursor = conn.cursor()

        # Delete zone products first
        cursor.execute("DELETE FROM zone_products WHERE zone_id = ?", (zone_id,))
        # Delete zone
        cursor.execute("DELETE FROM warehouse_zones WHERE zone_id = ?", (zone_id,))

        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()

        return deleted

    def get_zone_by_id(self, zone_id: str) -> Optional[Zone]:
        """Get a specific zone by zone_id."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM warehouse_zones WHERE zone_id = ?", (zone_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return None

        # Get products in zone
        cursor.execute("SELECT sku FROM zone_products WHERE zone_id = ?", (zone_id,))
        product_rows = cursor.fetchall()
        products = [str(p["sku"]) for p in product_rows]

        conn.close()

        return Zone(
            zone_id=row["zone_id"],
            name=row["name"] or "",
            location=row["location"] or "",
            capacity=int(row["capacity"]) if row["capacity"] else 0,
            current_occupancy=int(row["current_occupancy"]) if row["current_occupancy"] else 0,
            products=products,
        )

