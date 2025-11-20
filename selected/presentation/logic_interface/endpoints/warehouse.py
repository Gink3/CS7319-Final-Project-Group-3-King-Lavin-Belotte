"""Warehouse management endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException

from ..client import BusinessLogicAPIClient, BusinessLogicAPIError
from ..models import FloorMapResponse

LOG = logging.getLogger(__name__)
router = APIRouter(prefix="/warehouse", tags=["warehouse"])


async def get_client() -> BusinessLogicAPIClient:
    """Dependency to get the Business Logic API client."""
    from ..main import business_logic_client
    return business_logic_client


@router.get("/floor-map", response_model=FloorMapResponse)
async def get_floor_map(
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get warehouse floor map layout and zone information."""
    try:
        floor_map = await client.get_floor_map()
        if isinstance(floor_map, dict):
            return FloorMapResponse(**floor_map)
        return floor_map
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get floor map: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))

