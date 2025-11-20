"""Product repository for database access."""

import sqlite3
from typing import List, Optional

from api.core.database import DatabaseConnection
from .product_model import Product


class ProductRepository:
    """Repository for product data access."""

    @staticmethod
    def get_connection() -> sqlite3.Connection:
        """Get database connection."""
        return DatabaseConnection.get_instance().get_connection()

    @staticmethod
    def get_all(include_inactive: bool = False) -> List[Product]:
        """Get all products."""
        conn = ProductRepository.get_connection()
        cursor = conn.cursor()

        if include_inactive:
            cursor.execute("SELECT * FROM products ORDER BY product_name")
        else:
            cursor.execute("SELECT * FROM products WHERE is_active = 1 ORDER BY product_name")

        rows = cursor.fetchall()
        conn.close()

        products = []
        for row in rows:
            # Column indices: 0=id, 1=sku, 2=product_name, 3=product_desc, 4=category, 5=unit_price, 6=vendor, 7=is_active
            products.append(Product(
                id=row[0],
                sku=row[1] or "",  # sku is column 1
                name=row[2] or "",  # product_name is column 2
                description=row[3] or "",
                category=row[4] or "",
                unit_price=row[5] or 0.0,
                vendor=row[6] or "",
                is_active=bool(row[7]) if row[7] is not None else True,
            ))
        return products

    @staticmethod
    def get_by_sku(sku: str) -> Optional[Product]:
        """Get product by SKU."""
        conn = ProductRepository.get_connection()
        cursor = conn.cursor()

        # Trim whitespace from SKU to handle any encoding issues
        sku_trimmed = sku.strip()
        cursor.execute("SELECT * FROM products WHERE sku = ?", (sku_trimmed,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        # Column indices: 0=id, 1=sku, 2=product_name, 3=product_desc, 4=category, 5=unit_price, 6=vendor, 7=is_active
        return Product(
            id=row[0],
            sku=row[1] or "",  # sku is column 1
            name=row[2] or "",  # product_name is column 2
            description=row[3] or "",
            category=row[4] or "",
            unit_price=row[5] or 0.0,
            vendor=row[6] or "",
            is_active=bool(row[7]) if row[7] is not None else True,
        )

    @staticmethod
    def create(product: Product) -> Product:
        """Create a new product."""
        conn = ProductRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """INSERT INTO products (sku, product_name, product_desc, category, unit_price, vendor, is_active)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                product.sku,
                product.name,
                product.description,
                product.category,
                product.unit_price,
                product.vendor,
                1 if product.is_active else 0,
            ),
        )
        conn.commit()
        product_id = cursor.lastrowid
        conn.close()

        product.id = product_id
        return product

    @staticmethod
    def update(sku: str, product: Product) -> Optional[Product]:
        """Update an existing product."""
        conn = ProductRepository.get_connection()
        cursor = conn.cursor()

        # Trim whitespace from SKU to handle any encoding issues
        sku_trimmed = sku.strip()
        cursor.execute(
            """UPDATE products 
               SET product_name = ?, product_desc = ?, category = ?, unit_price = ?, vendor = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
               WHERE sku = ?""",
            (
                product.name,
                product.description,
                product.category,
                product.unit_price,
                product.vendor,
                1 if product.is_active else 0,
                sku_trimmed,
            ),
        )
        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        if not updated:
            return None

        return ProductRepository.get_by_sku(sku_trimmed)

    @staticmethod
    def archive(sku: str) -> bool:
        """Archive/deactivate a product."""
        conn = ProductRepository.get_connection()
        cursor = conn.cursor()

        # Trim whitespace from SKU to handle any encoding issues
        sku_trimmed = sku.strip()
        cursor.execute(
            "UPDATE products SET is_active = 0, updated_at = CURRENT_TIMESTAMP WHERE sku = ?",
            (sku_trimmed,),
        )
        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        return updated
