"""Accounting service with business logic - Accounting Processing."""

import sqlite3
from typing import Dict, Any
from datetime import datetime
import uuid

from api.core.database import DatabaseConnection


class AccountingService:
    """Service for accounting business logic - Accounting Processing."""

    @staticmethod
    def get_connection() -> sqlite3.Connection:
        """Get database connection."""
        return DatabaseConnection.get_instance().get_connection()

    @staticmethod
    def get_financial_summary() -> Dict[str, Any]:
        """Get financial summary - Accounting Processing."""
        conn = AccountingService.get_connection()
        cursor = conn.cursor()

        # Total revenue from fulfilled sales orders
        cursor.execute("""
            SELECT SUM(ol.quantity * ol.unit_price)
            FROM order_lines ol
            JOIN orders o ON ol.order_id = o.order_id
            WHERE o.order_type = 'sales' AND o.status = 'fulfilled'
        """)
        total_revenue = cursor.fetchone()[0] or 0.0

        # Total expenses from purchase orders
        cursor.execute("""
            SELECT SUM(ol.quantity * ol.unit_price)
            FROM order_lines ol
            JOIN orders o ON ol.order_id = o.order_id
            WHERE o.order_type = 'purchase' AND o.status = 'fulfilled'
        """)
        total_expenses = cursor.fetchone()[0] or 0.0

        # Pending invoices
        cursor.execute("""
            SELECT COUNT(*) FROM accounting_transactions
            WHERE transaction_type = 'invoice' AND amount > 0
        """)
        pending_invoices = cursor.fetchone()[0] or 0

        conn.close()

        return {
            "total_revenue": float(total_revenue),
            "total_expenses": float(total_expenses),
            "net_profit": float(total_revenue - total_expenses),
            "pending_invoices": pending_invoices,
        }

    @staticmethod
    def record_transaction(transaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Record a financial transaction - Accounting Processing."""
        conn = AccountingService.get_connection()
        cursor = conn.cursor()

        transaction_id = str(uuid.uuid4())

        cursor.execute(
            """INSERT INTO accounting_transactions 
               (transaction_id, transaction_type, amount, currency, description, order_id, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                transaction_id,
                transaction_data.get("transaction_type", "adjustment"),
                transaction_data.get("amount", 0.0),
                transaction_data.get("currency", "USD"),
                transaction_data.get("description", ""),
                transaction_data.get("order_id"),
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        conn.close()

        return {
            "transaction_id": transaction_id,
            "status": "recorded",
            **transaction_data,
        }

