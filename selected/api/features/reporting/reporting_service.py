"""Reporting service with business logic - Forecasting and Trends."""

from typing import Dict, Any
from datetime import datetime, timedelta

from .reporting_repository import ReportingRepository
from .reporting_model import DashboardMetrics, FloorMap


class ReportingService:
    """Service for reporting business logic - Forecasting and Trends."""

    @staticmethod
    def get_dashboard_metrics() -> Dict[str, Any]:
        """Get dashboard metrics with forecasting."""
        metrics = ReportingRepository.get_dashboard_metrics()

        # Business logic: Calculate trends and forecasts
        metrics["sales_trends"] = ReportingService._calculate_sales_trends()
        metrics["inventory_trends"] = ReportingService._calculate_inventory_trends()
        metrics["recent_activity"] = ReportingService._get_recent_activity()

        return metrics

    @staticmethod
    def get_floor_map() -> FloorMap:
        """Get warehouse floor map."""
        return ReportingRepository.get_floor_map()

    @staticmethod
    def _calculate_sales_trends() -> Dict[str, Any]:
        """Calculate sales trends - Forecasting."""
        # Business logic: Analyze order trends
        from api.features.order.order_repository import OrderRepository

        orders = OrderRepository.get_all()
        sales_orders = [o for o in orders if o.type.value == "sales" and o.status.value == "fulfilled"]

        total_sales = sum(o.total_amount for o in sales_orders)
        avg_order_value = total_sales / len(sales_orders) if sales_orders else 0

        return {
            "total_sales": total_sales,
            "order_count": len(sales_orders),
            "average_order_value": avg_order_value,
            "trend": "stable",  # Simplified
        }

    @staticmethod
    def _calculate_inventory_trends() -> Dict[str, Any]:
        """Calculate inventory trends - Forecasting."""
        # Business logic: Analyze inventory levels
        from api.features.inventory.inventory_repository import InventoryRepository

        items = InventoryRepository.get_all()
        # Calculate total inventory value: sum of (quantity_on_hand * unit_price) for each item
        # This ensures value updates correctly when quantities or prices change
        total_value = sum(item.product.unit_price * item.quantity_on_hand for item in items)
        total_items = len(items)

        return {
            "total_value": float(total_value),
            "total_items": total_items,
            "average_value_per_item": float(total_value / total_items) if total_items else 0.0,
            "trend": "stable",  # Simplified
        }

    @staticmethod
    def _get_recent_activity() -> list:
        """Get recent activity."""
        # Business logic: Get recent inventory adjustments and orders
        conn = ReportingRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT 'inventory' as type, sku, reason, performed_at
            FROM inventory_events
            ORDER BY performed_at DESC
            LIMIT 10
        """)

        activities = []
        for row in cursor.fetchall():
            activities.append({
                "type": row[0],
                "sku": row[1],
                "description": row[2],
                "timestamp": row[3],
            })

        conn.close()
        return activities

