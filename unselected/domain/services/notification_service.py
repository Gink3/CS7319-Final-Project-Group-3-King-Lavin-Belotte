"""Notification service with business logic."""

from typing import List, Optional
from datetime import datetime
import uuid

from ..repositories.notification_repository import NotificationRepository
from ..models.notification_model import Notification, NotificationCreate, NotificationType


class NotificationService:
    """Service for notification business logic."""

    def __init__(self, repository: Optional[NotificationRepository] = None):
        """Initialize service with repository."""
        self.repository = repository or NotificationRepository()

    def get_notifications(self) -> List[Notification]:
        """Get all notifications."""
        return self.repository.get_all()

    def get_notification_by_id(self, notification_id: int) -> Notification:
        """Get notification by ID."""
        notification = self.repository.get_by_id(notification_id)
        if not notification:
            raise ValueError(f"Notification with ID '{notification_id}' not found")
        return notification

    def get_notification_by_notification_id(self, notification_id: str) -> Notification:
        """Get notification by notification_id."""
        notification = self.repository.get_by_notification_id(notification_id)
        if not notification:
            raise ValueError(f"Notification with notification_id '{notification_id}' not found")
        return notification

    def create_notification(self, notification_data: NotificationCreate) -> Notification:
        """Create a new notification."""
        # Business logic: Validate required fields
        if not notification_data.title:
            raise ValueError("Notification title is required")
        if not notification_data.body:
            raise ValueError("Notification body is required")

        # Business logic: Generate notification_id if not provided
        notification_id = notification_data.notification_id
        if not notification_id:
            notification_id = str(uuid.uuid4())

        # Business logic: Validate notification type
        try:
            notification_type = NotificationType(notification_data.notification_type)
        except ValueError:
            notification_type = NotificationType.SYSTEM

        # Business logic: Set created_at if not provided
        created_at = notification_data.created_at or datetime.now()

        notification = Notification(
            notification_id=notification_id,
            notification_type=notification_type,
            title=notification_data.title,
            body=notification_data.body,
            read=notification_data.read,
            created_at=created_at,
        )

        return self.repository.create(notification)

    def update_notification(self, notification_id: int, notification_data: NotificationCreate) -> Notification:
        """Update an existing notification."""
        # Business logic: Validate notification exists
        existing = self.repository.get_by_id(notification_id)
        if not existing:
            raise ValueError(f"Notification with ID '{notification_id}' not found")

        # Business logic: Validate required fields
        if not notification_data.title:
            raise ValueError("Notification title is required")
        if not notification_data.body:
            raise ValueError("Notification body is required")

        # Business logic: Validate notification type
        try:
            notification_type = NotificationType(notification_data.notification_type)
        except ValueError:
            notification_type = existing.notification_type

        notification = Notification(
            id=existing.id,
            notification_id=existing.notification_id,
            notification_type=notification_type,
            title=notification_data.title,
            body=notification_data.body,
            read=notification_data.read,
            created_at=existing.created_at,
        )

        updated = self.repository.update(notification_id, notification)
        if not updated:
            raise ValueError(f"Failed to update notification with ID '{notification_id}'")

        return updated

    def mark_as_read(self, notification_id: int) -> bool:
        """Mark a notification as read."""
        # Business logic: Validate notification exists
        existing = self.repository.get_by_id(notification_id)
        if not existing:
            raise ValueError(f"Notification with ID '{notification_id}' not found")

        return self.repository.mark_as_read(notification_id)

    def delete_notification(self, notification_id: int) -> bool:
        """Delete a notification."""
        # Business logic: Validate notification exists
        existing = self.repository.get_by_id(notification_id)
        if not existing:
            raise ValueError(f"Notification with ID '{notification_id}' not found")

        return self.repository.delete(notification_id)

    def get_unread_count(self) -> int:
        """Get count of unread notifications."""
        return self.repository.get_unread_count()

    def create_stock_alert(self, sku: str, quantity: int, level: str) -> Notification:
        """Create a stock alert notification."""
        notification_data = NotificationCreate(
            notification_type="inventory",
            title=f"Stock Alert: {sku}",
            body=f"Stock level is {level}. Current quantity: {quantity}",
            read=False,
        )
        return self.create_notification(notification_data)

    def create_new_item_notification(self, sku: str, product_name: str, quantity: int) -> Notification:
        """Create a notification when a new inventory item is added."""
        notification_data = NotificationCreate(
            notification_type="inventory",
            title=f"New Inventory Item: {product_name}",
            body=f"SKU {sku} has been added to inventory with initial quantity: {quantity}",
            read=False,
        )
        return self.create_notification(notification_data)

