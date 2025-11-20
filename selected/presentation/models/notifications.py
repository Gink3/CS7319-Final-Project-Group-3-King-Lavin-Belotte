from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class NotificationType(Enum):
    """Notification type enumeration - matches Business Logic Layer."""
    SYSTEM = "system"
    ALERT = "alert"
    ORDER = "order"
    INVENTORY = "inventory"
    APPROVAL = "approval"
    
    @classmethod
    def from_string(cls, value: str) -> "NotificationType":
        """Safely convert a string to NotificationType, with fallback mapping."""
        # Map legacy values to new values
        legacy_mapping = {
            "stock_alert": "alert",
            "order_update": "order",
        }
        
        # Use mapped value if it's a legacy type
        mapped_value = legacy_mapping.get(value.lower(), value.lower())
        
        try:
            return cls(mapped_value)
        except ValueError:
            # Fallback to SYSTEM if unknown type
            return cls.SYSTEM


@dataclass(slots=True)
class NotificationMessage:
    notification_id: str
    notification_type: NotificationType
    title: str
    body: str
    created_at: datetime
    read: bool = False

