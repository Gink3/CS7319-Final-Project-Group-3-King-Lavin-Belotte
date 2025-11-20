"""User management endpoints."""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException

from ..client import BusinessLogicAPIClient, BusinessLogicAPIError
from ..models import UserResponse

LOG = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["users"])


async def get_client() -> BusinessLogicAPIClient:
    """Dependency to get the Business Logic API client."""
    from ..main import business_logic_client
    return business_logic_client


@router.get("", response_model=List[UserResponse])
async def get_users(
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get all user accounts."""
    try:
        users = await client.get_users()
        result = []
        for user in users:
            if isinstance(user, dict):
                result.append(
                    UserResponse(
                        user_id=str(user.get("user_id", "")),
                        name=user.get("name", ""),
                        email=user.get("email", ""),
                        role=user.get("role", "warehouse_employee"),
                        permissions=list(user.get("permissions", [])),
                        is_active=bool(user.get("is_active", True)),
                    )
                )
            else:
                result.append(UserResponse(**user) if isinstance(user, dict) else user)
        return result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get users: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))

