"""Notification service with business logic."""

from typing import List
from datetime import datetime
import uuid

from .notification_repository import NotificationRepository
from .notification_model import Notification, NotificationType


class NotificationService:
    """Service for notification business logic."""

    @staticmethod
    def get_notifications() -> List[Notification]:
        """Get all notifications."""
        return NotificationRepository.get_all()

    @staticmethod
    def create_stock_alert(sku: str, quantity: int, level: str) -> None:
        """Create a stock alert notification."""
        conn = NotificationRepository.get_connection()
        cursor = conn.cursor()

        notification_id = str(uuid.uuid4())
        title = f"Stock Alert: {sku}"
        body = f"Stock level is {level}. Current quantity: {quantity}"

        cursor.execute(
            """INSERT INTO notifications (notification_id, notification_type, title, body, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                notification_id,
                NotificationType.INVENTORY.value,
                title,
                body,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        conn.close()

    @staticmethod
    def create_new_item_notification(sku: str, product_name: str, quantity: int) -> None:
        """Create a notification when a new inventory item is added."""
        conn = NotificationRepository.get_connection()
        cursor = conn.cursor()

        notification_id = str(uuid.uuid4())
        title = f"New Inventory Item: {product_name}"
        body = f"SKU {sku} has been added to inventory with initial quantity: {quantity}"

        cursor.execute(
            """INSERT INTO notifications (notification_id, notification_type, title, body, created_at)
               VALUES (?, ?, ?, ?, ?)""",
            (
                notification_id,
                NotificationType.INVENTORY.value,
                title,
                body,
                datetime.now().isoformat(),
            ),
        )
        conn.commit()
        conn.close()

