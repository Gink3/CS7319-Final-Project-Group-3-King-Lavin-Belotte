"""Inventory management endpoints."""

import logging
from typing import List

from fastapi import APIRouter, Depends, HTTPException

from ..client import BusinessLogicAPIClient, BusinessLogicAPIError
from ..models import (
    InventoryAdjustmentRequest,
    InventoryItemResponse,
    StockAlertResponse,
)

LOG = logging.getLogger(__name__)
router = APIRouter(prefix="/inventory", tags=["inventory"])


async def get_client() -> BusinessLogicAPIClient:
    """Dependency to get the Business Logic API client."""
    from ..main import business_logic_client
    return business_logic_client


@router.get("", response_model=List[InventoryItemResponse])
async def get_inventory(
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get all inventory items."""
    try:
        items = await client.get_inventory()
        result = []
        for item in items:
            if isinstance(item, dict):
                # Transform product data if needed
                product_data = item.get("product", {})
                if not isinstance(product_data, dict):
                    product_data = {}
                
                result.append(
                    InventoryItemResponse(
                        product={
                            "sku": product_data.get("sku", ""),
                            "name": product_data.get("name", ""),
                            "description": product_data.get("description", ""),
                            "category": product_data.get("category", ""),
                            "unit_price": float(product_data.get("unit_price", 0.0)),
                            "vendor": product_data.get("vendor", ""),
                            "is_active": bool(product_data.get("is_active", True)),
                        },
                        quantity_on_hand=int(item.get("quantity_on_hand", 0)),
                        quantity_reserved=int(item.get("quantity_reserved", 0)),
                        location=item.get("location", "N/A"),
                        batch_number=item.get("batch_number"),
                        expiration_date=item.get("expiration_date"),
                    )
                )
            else:
                result.append(InventoryItemResponse(**item) if isinstance(item, dict) else item)
        return result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get inventory: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))


@router.post("/adjust", response_model=InventoryItemResponse)
async def adjust_inventory(
    adjustment: InventoryAdjustmentRequest,
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Adjust inventory quantity (increase or decrease)."""
    try:
        adjustment_data = adjustment.model_dump()
        result = await client.adjust_inventory(adjustment_data)
        return InventoryItemResponse(**result) if isinstance(result, dict) else result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to adjust inventory: %s", str(e))
        if e.status_code == 404:
            raise HTTPException(
                status_code=404, detail="Inventory adjustment endpoint not implemented"
            )
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))


@router.get("/alerts", response_model=List[StockAlertResponse])
async def get_stock_alerts(
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get stock alerts (low stock, out of stock, etc.)."""
    try:
        alerts = await client.get_stock_alerts()
        result = []
        for alert in alerts:
            if isinstance(alert, dict):
                result.append(
                    StockAlertResponse(
                        sku=alert.get("sku", ""),
                        message=alert.get("message", ""),
                        level=alert.get("level", "info"),
                        current_quantity=int(alert.get("current_quantity", 0)),
                        reorder_point=int(alert.get("reorder_point", 0)),
                    )
                )
            else:
                result.append(StockAlertResponse(**alert) if isinstance(alert, dict) else alert)
        return result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get stock alerts: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))

