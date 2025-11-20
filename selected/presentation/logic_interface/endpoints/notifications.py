"""Notification endpoints."""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException

from ..client import BusinessLogicAPIClient, BusinessLogicAPIError
from ..models import NotificationResponse

LOG = logging.getLogger(__name__)
router = APIRouter(prefix="/notifications", tags=["notifications"])


async def get_client() -> BusinessLogicAPIClient:
    """Dependency to get the Business Logic API client."""
    from ..main import business_logic_client
    return business_logic_client


@router.get("", response_model=List[NotificationResponse])
async def get_notifications(
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get all notification messages."""
    try:
        notifications = await client.get_notifications()
        result = []
        for notification in notifications:
            if isinstance(notification, dict):
                result.append(
                    NotificationResponse(
                        notification_id=str(notification.get("notification_id", "")),
                        notification_type=notification.get("notification_type", "system"),
                        title=notification.get("title", ""),
                        body=notification.get("body", ""),
                        created_at=notification.get("created_at", ""),
                        read=bool(notification.get("read", False)),
                    )
                )
            else:
                result.append(
                    NotificationResponse(**notification)
                    if isinstance(notification, dict)
                    else notification
                )
        return result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get notifications: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))

