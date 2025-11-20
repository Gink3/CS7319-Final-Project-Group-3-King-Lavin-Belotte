"""Order repository for database access."""

import sqlite3
from datetime import datetime
from typing import List, Optional

from api.core.database import DatabaseConnection
from .order_model import Order, OrderLine, OrderType, OrderStatus, PaymentStatus


class OrderRepository:
    """Repository for order data access."""

    @staticmethod
    def get_connection() -> sqlite3.Connection:
        """Get database connection."""
        return DatabaseConnection.get_instance().get_connection()

    @staticmethod
    def get_all(order_type: Optional[str] = None) -> List[Order]:
        """Get all orders, optionally filtered by type."""
        conn = OrderRepository.get_connection()
        cursor = conn.cursor()

        if order_type:
            cursor.execute("""
                SELECT * FROM orders WHERE order_type = ? ORDER BY placed_at DESC
            """, (order_type,))
        else:
            cursor.execute("SELECT * FROM orders ORDER BY placed_at DESC")

        rows = cursor.fetchall()
        orders = []

        for row in rows:
            # Column indices: 0=id, 1=order_id, 2=order_type, 3=status, 4=payment_status,
            # 5=counterparty, 6=placed_at, 7=approved_by, 8=approved_at, 9=created_at, 10=updated_at
            order_id = row[1]
            # Get order lines
            cursor.execute("SELECT * FROM order_lines WHERE order_id = ?", (order_id,))
            line_rows = cursor.fetchall()

            lines = [
                OrderLine(sku=line[2], quantity=line[3], unit_price=line[4])
                for line in line_rows
            ]

            # Parse placed_at (row[6]) - handle both datetime strings and None
            placed_at = datetime.now()
            if row[6]:
                try:
                    placed_at_str = str(row[6])
                    if "T" in placed_at_str or "-" in placed_at_str or ":" in placed_at_str:
                        placed_at = datetime.fromisoformat(placed_at_str.replace("Z", "+00:00"))
                    else:
                        # If it's not a valid datetime string, use current time
                        placed_at = datetime.now()
                except (ValueError, AttributeError):
                    placed_at = datetime.now()
            
            # Parse approved_at (row[8])
            approved_at = None
            if row[8]:
                try:
                    approved_at_str = str(row[8])
                    if "T" in approved_at_str or "-" in approved_at_str or ":" in approved_at_str:
                        approved_at = datetime.fromisoformat(approved_at_str.replace("Z", "+00:00"))
                except (ValueError, AttributeError):
                    pass

            orders.append(Order(
                id=row[0],
                order_id=order_id,
                type=OrderType(row[2]),  # order_type
                status=OrderStatus(row[3]),  # status
                payment_status=PaymentStatus(row[4]),  # payment_status
                placed_at=placed_at,  # placed_at (row[6])
                counterparty=row[5] or "",  # counterparty (row[5])
                lines=lines,
                approved_by=row[7],  # approved_by
                approved_at=approved_at,  # approved_at (row[8])
            ))

        conn.close()
        return orders

    @staticmethod
    def get_by_id(order_id: str) -> Optional[Order]:
        """Get order by order_id."""
        conn = OrderRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            return None

        # Get order lines
        cursor.execute("SELECT * FROM order_lines WHERE order_id = ?", (order_id,))
        line_rows = cursor.fetchall()

        lines = [
            OrderLine(sku=line[2], quantity=line[3], unit_price=line[4])
            for line in line_rows
        ]

        # Column indices: 0=id, 1=order_id, 2=order_type, 3=status, 4=payment_status,
        # 5=counterparty, 6=placed_at, 7=approved_by, 8=approved_at, 9=created_at, 10=updated_at
        # Parse placed_at (row[6]) - handle both datetime strings and None
        placed_at = datetime.now()
        if row[6]:
            try:
                placed_at_str = str(row[6])
                if "T" in placed_at_str or "-" in placed_at_str or ":" in placed_at_str:
                    placed_at = datetime.fromisoformat(placed_at_str.replace("Z", "+00:00"))
                else:
                    # If it's not a valid datetime string, use current time
                    placed_at = datetime.now()
            except (ValueError, AttributeError):
                placed_at = datetime.now()
        
        # Parse approved_at (row[8])
        approved_at = None
        if row[8]:
            try:
                approved_at_str = str(row[8])
                if "T" in approved_at_str or "-" in approved_at_str or ":" in approved_at_str:
                    approved_at = datetime.fromisoformat(approved_at_str.replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                pass

        order = Order(
            id=row[0],
            order_id=row[1],
            type=OrderType(row[2]),  # order_type
            status=OrderStatus(row[3]),  # status
            payment_status=PaymentStatus(row[4]),  # payment_status
            placed_at=placed_at,  # placed_at (row[6])
            counterparty=row[5] or "",  # counterparty (row[5])
            lines=lines,
            approved_by=row[7],  # approved_by
            approved_at=approved_at,  # approved_at (row[8])
        )

        conn.close()
        return order

    @staticmethod
    def create(order: Order) -> Order:
        """Create a new order."""
        conn = OrderRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute(
            """INSERT INTO orders (order_id, order_type, status, payment_status, counterparty, placed_at)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (
                order.order_id,
                order.type.value,
                order.status.value,
                order.payment_status.value,
                order.counterparty,
                order.placed_at.isoformat(),
            ),
        )

        # Insert order lines
        for line in order.lines:
            cursor.execute(
                """INSERT INTO order_lines (order_id, sku, quantity, unit_price)
                   VALUES (?, ?, ?, ?)""",
                (order.order_id, line.sku, line.quantity, line.unit_price),
            )

        conn.commit()
        conn.close()

        return order

    @staticmethod
    def update_status(order_id: str, status: str, approved_by: Optional[str] = None, payment_status: Optional[str] = None) -> Optional[Order]:
        """Update order status and optionally payment status."""
        conn = OrderRepository.get_connection()
        cursor = conn.cursor()

        if status == "approved" and approved_by:
            if payment_status:
                cursor.execute(
                    """UPDATE orders 
                       SET status = ?, payment_status = ?, approved_by = ?, approved_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                       WHERE order_id = ?""",
                    (status, payment_status, approved_by, order_id),
                )
            else:
                cursor.execute(
                    """UPDATE orders 
                       SET status = ?, approved_by = ?, approved_at = CURRENT_TIMESTAMP, updated_at = CURRENT_TIMESTAMP
                       WHERE order_id = ?""",
                    (status, approved_by, order_id),
                )
        else:
            if payment_status:
                cursor.execute(
                    """UPDATE orders 
                       SET status = ?, payment_status = ?, updated_at = CURRENT_TIMESTAMP
                       WHERE order_id = ?""",
                    (status, payment_status, order_id),
                )
            else:
                cursor.execute(
                    """UPDATE orders 
                       SET status = ?, updated_at = CURRENT_TIMESTAMP
                       WHERE order_id = ?""",
                    (status, order_id),
                )

        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        if not updated:
            return None

        return OrderRepository.get_by_id(order_id)

