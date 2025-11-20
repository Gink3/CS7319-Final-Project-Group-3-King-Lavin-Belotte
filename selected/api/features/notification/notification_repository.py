"""Notification repository for database access."""

import sqlite3
from datetime import datetime
from typing import List

from api.core.database import DatabaseConnection
from .notification_model import Notification, NotificationType


class NotificationRepository:
    """Repository for notification data access."""

    @staticmethod
    def get_connection() -> sqlite3.Connection:
        """Get database connection."""
        return DatabaseConnection.get_instance().get_connection()

    @staticmethod
    def get_all() -> List[Notification]:
        """Get all notifications."""
        conn = NotificationRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM notifications ORDER BY created_at DESC")

        rows = cursor.fetchall()
        conn.close()

        notifications = []
        for row in rows:
            created_at = datetime.fromisoformat(row[7].replace("Z", "+00:00")) if row[7] else datetime.now()

            notifications.append(Notification(
                id=row[0],
                notification_id=row[1] or "",
                notification_type=NotificationType(row[2]) if row[2] else NotificationType.SYSTEM,
                title=row[3] or "",
                body=row[4] or "",
                user_id=row[5],
                read=bool(row[6]) if row[6] is not None else False,
                created_at=created_at,
            ))
        return notifications

