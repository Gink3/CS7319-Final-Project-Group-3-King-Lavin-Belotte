"""Order management endpoints."""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..client import BusinessLogicAPIClient, BusinessLogicAPIError
from ..models import OrderCreate, OrderResponse, OrderStatusUpdate

LOG = logging.getLogger(__name__)
router = APIRouter(prefix="/orders", tags=["orders"])


async def get_client() -> BusinessLogicAPIClient:
    """Dependency to get the Business Logic API client."""
    from ..main import business_logic_client
    return business_logic_client


@router.get("", response_model=List[OrderResponse])
async def get_orders(
    order_type: Optional[str] = Query(None, alias="order_type"),
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get all orders, optionally filtered by type."""
    try:
        orders = await client.get_orders(order_type=order_type)
        result = []
        for order in orders:
            if isinstance(order, dict):
                result.append(
                    OrderResponse(
                        order_id=str(order.get("order_id", "")),
                        type=order.get("type", "purchase"),
                        status=order.get("status", "draft"),
                        payment_status=order.get("payment_status", "unpaid"),
                        placed_at=order.get("placed_at", ""),
                        counterparty=order.get("counterparty", ""),
                        lines=[
                            {
                                "sku": line.get("sku", ""),
                                "quantity": int(line.get("quantity", 0)),
                                "unit_price": float(line.get("unit_price", 0.0)),
                            }
                            for line in order.get("lines", [])
                        ],
                    )
                )
            else:
                result.append(OrderResponse(**order) if isinstance(order, dict) else order)
        return result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get orders: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))


@router.post("", response_model=OrderResponse, status_code=201)
async def create_order(
    order: OrderCreate,
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Create a new order."""
    try:
        order_data = order.model_dump()
        result = await client.create_order(order_data)
        return OrderResponse(**result) if isinstance(result, dict) else result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to create order: %s", str(e))
        if e.status_code == 404:
            raise HTTPException(
                status_code=404, detail="Order creation endpoint not implemented"
            )
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))


@router.patch("/{order_id}", response_model=OrderResponse)
async def update_order_status(
    order_id: str,
    status_update: OrderStatusUpdate,
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Update order status."""
    try:
        result = await client.update_order_status(order_id, status_update.status)
        return OrderResponse(**result) if isinstance(result, dict) else result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to update order status: %s", str(e))
        if e.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found")
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))

