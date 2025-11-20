"""Notification models for the microservices architecture."""

from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class NotificationType(str, Enum):
    """Notification type enumeration."""

    INVENTORY = "inventory"
    ORDER = "order"
    SYSTEM = "system"
    ALERT = "alert"


class Notification(BaseModel):
    """Notification model."""

    id: Optional[int] = None
    notification_id: str
    notification_type: NotificationType = NotificationType.SYSTEM
    title: str
    body: str
    read: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class NotificationCreate(BaseModel):
    """Notification creation model."""

    notification_id: Optional[str] = None
    notification_type: str = "system"
    title: str
    body: str
    read: bool = False
    created_at: Optional[datetime] = None

