"""Notification models for Business Logic Layer."""

from pydantic import BaseModel
from datetime import datetime
from typing import Optional
from enum import Enum


class NotificationType(str, Enum):
    """Notification type enumeration."""

    SYSTEM = "system"
    ALERT = "alert"
    ORDER = "order"
    INVENTORY = "inventory"
    APPROVAL = "approval"


class Notification(BaseModel):
    """Notification model."""

    id: Optional[int] = None
    notification_id: str
    notification_type: NotificationType
    title: str
    body: str = ""
    user_id: Optional[str] = None
    read: bool = False
    created_at: datetime

    class Config:
        from_attributes = True

