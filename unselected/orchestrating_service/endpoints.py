"""API endpoints for the Orchestrating Service."""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from .orchestrator import Orchestrator

LOG = logging.getLogger(__name__)
router = APIRouter()


async def get_orchestrator() -> Orchestrator:
    """Dependency to get the orchestrator instance."""
    from .main import orchestrator
    return orchestrator


# ============================================================================
# Product Endpoints
# ============================================================================

@router.get("/products", response_model=List[dict])
async def get_products(
    include_inactive: bool = Query(False, alias="include_inactive"),
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get all products."""
    try:
        return await orchestrator.get_products(include_inactive=include_inactive)
    except Exception as e:
        LOG.error(f"Failed to get products: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/products", response_model=dict, status_code=201)
async def create_product(
    product: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Create a new product."""
    try:
        return await orchestrator.create_product(product)
    except HTTPException:
        # Re-raise HTTPException as-is (e.g., 503 Service Unavailable)
        raise
    except Exception as e:
        LOG.error(f"Failed to create product: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/products/{sku}", response_model=dict)
async def update_product(
    sku: str,
    product: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Update a product."""
    try:
        return await orchestrator.update_product(sku, product)
    except HTTPException:
        # Re-raise HTTPException as-is (e.g., 503 Service Unavailable)
        raise
    except Exception as e:
        LOG.error(f"Failed to update product: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/products/{sku}", status_code=204)
async def delete_product(
    sku: str,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Archive a product."""
    try:
        await orchestrator.delete_product(sku)
    except HTTPException:
        # Re-raise HTTPException as-is (e.g., 503 Service Unavailable)
        raise
    except Exception as e:
        LOG.error(f"Failed to delete product: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Inventory Endpoints
# ============================================================================

@router.get("/inventory", response_model=List[dict])
async def get_inventory(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get all inventory items."""
    try:
        return await orchestrator.get_inventory()
    except Exception as e:
        LOG.error(f"Failed to get inventory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/inventory/adjust", response_model=dict)
async def adjust_inventory(
    adjustment: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Adjust inventory quantity."""
    try:
        return await orchestrator.adjust_inventory(adjustment)
    except Exception as e:
        LOG.error(f"Failed to adjust inventory: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/inventory", response_model=dict, status_code=201)
async def create_inventory_item(
    item: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Create a new inventory item."""
    try:
        return await orchestrator.create_inventory_item(item)
    except HTTPException:
        raise
    except Exception as e:
        LOG.error(f"Failed to create inventory item: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/inventory/{item_id}", status_code=204)
async def delete_inventory_item(
    item_id: int,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Delete an inventory item."""
    try:
        await orchestrator.delete_inventory_item(item_id)
    except HTTPException:
        raise
    except Exception as e:
        LOG.error(f"Failed to delete inventory item: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/inventory/alerts", response_model=List[dict])
async def get_stock_alerts(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get stock alerts."""
    try:
        return await orchestrator.get_stock_alerts()
    except Exception as e:
        LOG.error(f"Failed to get stock alerts: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Order Endpoints
# ============================================================================

@router.get("/orders", response_model=List[dict])
async def get_orders(
    order_type: Optional[str] = Query(None, alias="order_type"),
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get all orders."""
    try:
        return await orchestrator.get_orders(order_type=order_type)
    except Exception as e:
        LOG.error(f"Failed to get orders: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/orders", response_model=dict, status_code=201)
async def create_order(
    order: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Create a new order."""
    try:
        return await orchestrator.create_order(order)
    except HTTPException:
        # Re-raise HTTPException as-is (e.g., 503 Service Unavailable)
        raise
    except Exception as e:
        LOG.error(f"Failed to create order: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/orders/{order_id}", response_model=dict)
async def update_order_status(
    order_id: str,
    status_update: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Update order status."""
    try:
        status = status_update.get("status")
        return await orchestrator.update_order_status(order_id, status)
    except HTTPException:
        # Re-raise HTTPException as-is (e.g., 503 Service Unavailable)
        raise
    except Exception as e:
        LOG.error(f"Failed to update order status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# User Endpoints
# ============================================================================

@router.get("/users", response_model=List[dict])
async def get_users(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get all users."""
    try:
        return await orchestrator.get_users()
    except Exception as e:
        LOG.error(f"Failed to get users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Notification Endpoints
# ============================================================================

@router.get("/notifications", response_model=List[dict])
async def get_notifications(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get all notifications."""
    try:
        return await orchestrator.get_notifications()
    except Exception as e:
        LOG.error(f"Failed to get notifications: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Reports Endpoints
# ============================================================================

@router.get("/reports/dashboard", response_model=dict)
async def get_dashboard_metrics(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get dashboard metrics."""
    try:
        return await orchestrator.get_dashboard_metrics()
    except Exception as e:
        LOG.error(f"Failed to get dashboard metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/warehouse/floor-map", response_model=dict)
async def get_floor_map(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get warehouse floor map."""
    try:
        return await orchestrator.get_floor_map()
    except Exception as e:
        LOG.error(f"Failed to get floor map: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Authentication Endpoints
# ============================================================================

@router.get("/auth/users", response_model=List[dict])
async def get_auth_users(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get all users from Auth Service."""
    try:
        return await orchestrator.get_auth_users()
    except Exception as e:
        LOG.error(f"Failed to get auth users: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/auth/users/{user_id}", response_model=dict)
async def get_auth_user(
    user_id: str,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get user by user_id from Auth Service."""
    try:
        return await orchestrator.get_auth_user(user_id)
    except Exception as e:
        LOG.error(f"Failed to get auth user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/auth/users/username/{username}", response_model=dict)
async def get_auth_user_by_username(
    username: str,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get user by username from Auth Service."""
    try:
        return await orchestrator.get_auth_user_by_username(username)
    except Exception as e:
        LOG.error(f"Failed to get auth user by username: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/users", response_model=dict, status_code=201)
async def create_auth_user(
    user: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Create a new user via Auth Service."""
    try:
        return await orchestrator.create_auth_user(user)
    except Exception as e:
        LOG.error(f"Failed to create auth user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/auth/users/{user_id}", response_model=dict)
async def update_auth_user(
    user_id: str,
    user: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Update an existing user via Auth Service."""
    try:
        return await orchestrator.update_auth_user(user_id, user)
    except Exception as e:
        LOG.error(f"Failed to update auth user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/auth/users/{user_id}", status_code=204)
async def delete_auth_user(
    user_id: str,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Delete a user via Auth Service."""
    try:
        await orchestrator.delete_auth_user(user_id)
    except Exception as e:
        LOG.error(f"Failed to delete auth user: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/auth/login", response_model=dict)
async def login(
    login_data: dict,
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Authenticate user login via Auth Service."""
    try:
        return await orchestrator.login(login_data)
    except Exception as e:
        LOG.error(f"Failed to login: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/auth/roles", response_model=dict)
async def get_roles(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """Get all available roles from Auth Service."""
    try:
        return await orchestrator.get_roles()
    except Exception as e:
        LOG.error(f"Failed to get roles: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Composite/Orchestrated Endpoints
# ============================================================================

@router.get("/dashboard", response_model=dict)
async def get_dashboard(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """
    Orchestrated endpoint that aggregates data from multiple services
    to build complete dashboard data.
    """
    try:
        return await orchestrator.get_dashboard_data()
    except Exception as e:
        LOG.error(f"Failed to orchestrate dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reports", response_model=dict)
async def get_reports(
    orchestrator: Orchestrator = Depends(get_orchestrator),
):
    """
    Orchestrated endpoint that aggregates data from multiple services
    to build complete reports data.
    """
    try:
        return await orchestrator.get_reports_data()
    except Exception as e:
        LOG.error(f"Failed to orchestrate reports: {e}")
        raise HTTPException(status_code=500, detail=str(e))

