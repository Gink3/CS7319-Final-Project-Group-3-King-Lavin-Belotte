"""Reporting models for the microservices architecture."""

from pydantic import BaseModel
from typing import List, Dict, Any, Optional


class DashboardMetrics(BaseModel):
    """Dashboard metrics model."""

    total_products: int = 0
    total_inventory_value: float = 0.0
    inventory_value: float = 0.0  # Alias for compatibility
    low_stock_items: int = 0
    pending_orders: int = 0
    open_orders: int = 0  # Alias for compatibility
    recent_activity: List[Dict[str, Any]] = []
    sales_trends: Dict[str, Any] = {}
    inventory_trends: Dict[str, Any] = {}

    class Config:
        from_attributes = True


class Zone(BaseModel):
    """Warehouse zone model."""

    zone_id: str
    name: str
    location: str = ""
    capacity: int = 0
    current_occupancy: int = 0
    products: List[str] = []

    class Config:
        from_attributes = True


class FloorMap(BaseModel):
    """Warehouse floor map model."""

    zones: List[Zone] = []
    layout: Dict[str, Any] = {}

    class Config:
        from_attributes = True

