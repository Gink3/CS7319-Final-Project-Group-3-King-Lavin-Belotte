"""Reports and analytics endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException

from ..client import BusinessLogicAPIClient, BusinessLogicAPIError
from ..models import DashboardMetricsResponse

LOG = logging.getLogger(__name__)
router = APIRouter(prefix="/reports", tags=["reports"])


async def get_client() -> BusinessLogicAPIClient:
    """Dependency to get the Business Logic API client."""
    from ..main import business_logic_client
    return business_logic_client


@router.get("/dashboard", response_model=DashboardMetricsResponse)
async def get_dashboard_metrics(
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get dashboard metrics and KPIs."""
    try:
        metrics = await client.get_dashboard_metrics()
        if isinstance(metrics, dict):
            return DashboardMetricsResponse(**metrics)
        return metrics
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get dashboard metrics: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))

