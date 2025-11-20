"""Notification repository for database access - Query layer."""

import sqlite3
import os
from typing import List, Optional
from pathlib import Path
from datetime import datetime

from ..models.notification_model import Notification, NotificationType


class NotificationRepository:
    """Repository for notification data access - Query layer."""

    def __init__(self, db_path: Optional[str] = None):
        """Initialize repository with database path."""
        if db_path is None:
            # Default to notifications.db in the repositories directory
            repo_dir = Path(__file__).parent
            db_path = str(repo_dir / "notifications.db")
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all(self) -> List[Notification]:
        """Get all notifications."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM notifications ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()

        notifications = []
        for row in rows:
            # Parse created_at
            created_at_str = row["created_at"]
            created_at = datetime.now()
            if created_at_str:
                try:
                    if isinstance(created_at_str, str):
                        created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                    else:
                        created_at = created_at_str
                except (ValueError, AttributeError):
                    created_at = datetime.now()

            notifications.append(Notification(
                id=row["id"],
                notification_id=row["notification_id"] or "",
                notification_type=NotificationType(row["notification_type"]) if row["notification_type"] else NotificationType.SYSTEM,
                title=row["title"] or "",
                body=row["body"] or "",
                read=bool(row["read"]) if row["read"] is not None else False,
                created_at=created_at,
            ))
        return notifications

    def get_by_id(self, notification_id: int) -> Optional[Notification]:
        """Get notification by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM notifications WHERE id = ?", (notification_id,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        # Parse created_at
        created_at_str = row["created_at"]
        created_at = datetime.now()
        if created_at_str:
            try:
                if isinstance(created_at_str, str):
                    created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                else:
                    created_at = created_at_str
            except (ValueError, AttributeError):
                created_at = datetime.now()

        return Notification(
            id=row["id"],
            notification_id=row["notification_id"] or "",
            notification_type=NotificationType(row["notification_type"]) if row["notification_type"] else NotificationType.SYSTEM,
            title=row["title"] or "",
            body=row["body"] or "",
            read=bool(row["read"]) if row["read"] is not None else False,
            created_at=created_at,
        )

    def get_by_notification_id(self, notification_id: str) -> Optional[Notification]:
        """Get notification by notification_id."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM notifications WHERE notification_id = ?", (notification_id,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        # Parse created_at
        created_at_str = row["created_at"]
        created_at = datetime.now()
        if created_at_str:
            try:
                if isinstance(created_at_str, str):
                    created_at = datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                else:
                    created_at = created_at_str
            except (ValueError, AttributeError):
                created_at = datetime.now()

        return Notification(
            id=row["id"],
            notification_id=row["notification_id"] or "",
            notification_type=NotificationType(row["notification_type"]) if row["notification_type"] else NotificationType.SYSTEM,
            title=row["title"] or "",
            body=row["body"] or "",
            read=bool(row["read"]) if row["read"] is not None else False,
            created_at=created_at,
        )

    def create(self, notification: Notification) -> Notification:
        """Create a new notification."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO notifications (notification_id, notification_type, title, body, read, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            notification.notification_id,
            notification.notification_type.value,
            notification.title,
            notification.body,
            1 if notification.read else 0,
            notification.created_at.isoformat() if notification.created_at else datetime.now().isoformat(),
        ))

        conn.commit()
        notification_id = cursor.lastrowid
        conn.close()

        notification.id = notification_id
        return notification

    def update(self, notification_id: int, notification: Notification) -> Optional[Notification]:
        """Update an existing notification."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE notifications 
            SET notification_id = ?, notification_type = ?, title = ?, body = ?, read = ?
            WHERE id = ?
        """, (
            notification.notification_id,
            notification.notification_type.value,
            notification.title,
            notification.body,
            1 if notification.read else 0,
            notification_id,
        ))

        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        if not updated:
            return None

        return self.get_by_id(notification_id)

    def mark_as_read(self, notification_id: int) -> bool:
        """Mark a notification as read."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("UPDATE notifications SET read = 1 WHERE id = ?", (notification_id,))
        conn.commit()
        updated = cursor.rowcount > 0
        conn.close()

        return updated

    def delete(self, notification_id: int) -> bool:
        """Delete a notification."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM notifications WHERE id = ?", (notification_id,))
        conn.commit()
        deleted = cursor.rowcount > 0
        conn.close()

        return deleted

    def get_unread_count(self) -> int:
        """Get count of unread notifications."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM notifications WHERE read = 0")
        count = cursor.fetchone()[0] or 0
        conn.close()

        return count

