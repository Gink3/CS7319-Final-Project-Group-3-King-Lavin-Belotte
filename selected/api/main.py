"""Main FastAPI application for Business Logic Layer."""

import logging
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.core.config import BusinessLogicConfig
from api.features.product.product_model import Product, ProductCreate, ProductUpdate
from api.features.product.product_service import ProductService
from api.features.inventory.inventory_model import InventoryItem, InventoryAdjustment, StockAlert
from api.features.inventory.inventory_service import InventoryService
from api.features.order.order_model import Order, OrderCreate, OrderStatusUpdate
from api.features.order.order_service import OrderService
from api.features.user.user_model import User, UserCreate
from api.features.user.user_service import UserService
from api.features.notification.notification_model import Notification
from api.features.notification.notification_service import NotificationService
from api.features.reporting.reporting_model import DashboardMetrics, FloorMap
from api.features.reporting.reporting_service import ReportingService
from api.features.accounting.accounting_service import AccountingService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
LOG = logging.getLogger(__name__)

# Load configuration
config = BusinessLogicConfig.from_env()

# Create FastAPI app
app = FastAPI(
    title="Business Logic Layer API",
    description="Business Logic Layer for Warehouse Inventory System",
    version="1.0.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
inventory_service = InventoryService(config)

# ============================================================================
# Exception Handlers
# ============================================================================

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Handle validation errors with detailed logging."""
    errors = exc.errors()
    LOG.error("Validation error: %s", errors)
    try:
        body = await request.body()
        LOG.error("Request body: %s", body.decode('utf-8') if body else "Empty")
    except Exception as e:
        LOG.error("Could not read request body: %s", e)
    return JSONResponse(
        status_code=422,
        content={"detail": errors},
    )

# ============================================================================
# Product Endpoints
# ============================================================================

@app.get("/products", response_model=List[Product])
def get_products(include_inactive: bool = Query(False, alias="include_inactive")):
    """Get all products."""
    try:
        return ProductService.get_products(include_inactive=include_inactive)
    except Exception as e:
        LOG.error("Failed to get products: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/products/{sku}", response_model=Product)
def get_product_by_sku(sku: str):
    """Get product by SKU."""
    product = ProductService.get_product_by_sku(sku)
    if not product:
        raise HTTPException(status_code=404, detail=f"Product with SKU '{sku}' not found")
    return product

@app.post("/products", response_model=Product, status_code=201)
def create_product(product: ProductCreate):
    """Create a new product."""
    try:
        return ProductService.create_product(product)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        LOG.error("Failed to create product: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/products/{sku}", response_model=Product)
def update_product(sku: str, product: ProductUpdate):
    """Update an existing product."""
    try:
        updated = ProductService.update_product(sku, product)
        if not updated:
            raise HTTPException(status_code=404, detail=f"Product with SKU '{sku}' not found")
        return updated
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        LOG.error("Failed to update product: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/products/{sku}", status_code=204)
def delete_product(sku: str):
    """Archive/deactivate a product."""
    try:
        success = ProductService.archive_product(sku)
        if not success:
            raise HTTPException(status_code=404, detail=f"Product with SKU '{sku}' not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        LOG.error("Failed to archive product: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Inventory Endpoints
# ============================================================================

@app.get("/inventory", response_model=List[InventoryItem])
def get_inventory():
    """Get all inventory items."""
    try:
        return inventory_service.get_inventory()
    except Exception as e:
        LOG.error("Failed to get inventory: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/inventory/adjust", response_model=InventoryItem)
def adjust_inventory(adjustment: InventoryAdjustment):
    """Adjust inventory quantity."""
    try:
        LOG.info("Received inventory adjustment: sku=%s, delta=%s, reason=%s, performed_by=%s, performed_at=%s", 
                 adjustment.sku, adjustment.delta, adjustment.reason, adjustment.performed_by, adjustment.performed_at)
        LOG.info("Adjustment type: %s, performed_at type: %s", type(adjustment), type(adjustment.performed_at))
        result = inventory_service.adjust_inventory(adjustment)
        LOG.info("Inventory adjustment successful for SKU: %s", adjustment.sku)
        return result
    except ValueError as e:
        error_msg = str(e)
        LOG.warning("Validation error in inventory adjustment: %s", error_msg)
        raise HTTPException(status_code=400, detail=error_msg)
    except Exception as e:
        LOG.error("Failed to adjust inventory: %s", e, exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/inventory/alerts", response_model=List[StockAlert])
def get_stock_alerts():
    """Get stock alerts."""
    try:
        return inventory_service.get_stock_alerts()
    except Exception as e:
        LOG.error("Failed to get stock alerts: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Order Endpoints
# ============================================================================

@app.get("/orders", response_model=List[Order])
def get_orders(order_type: Optional[str] = Query(None, alias="order_type")):
    """Get all orders."""
    try:
        return OrderService.get_orders(order_type=order_type)
    except Exception as e:
        LOG.error("Failed to get orders: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/orders", response_model=Order, status_code=201)
def create_order(order: OrderCreate):
    """Create a new order."""
    try:
        return OrderService.create_order(order)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        LOG.error("Failed to create order: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.patch("/orders/{order_id}", response_model=Order)
def update_order_status(order_id: str, status_update: OrderStatusUpdate):
    """Update order status."""
    try:
        updated = OrderService.update_order_status(order_id, status_update)
        if not updated:
            raise HTTPException(status_code=404, detail=f"Order '{order_id}' not found")
        return updated
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        LOG.error("Failed to update order status: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# User Endpoints
# ============================================================================

@app.get("/users", response_model=List[User])
def get_users():
    """Get all users."""
    try:
        return UserService.get_users()
    except Exception as e:
        LOG.error("Failed to get users: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/users", response_model=User, status_code=201)
def create_user(user: UserCreate):
    """Create a new user."""
    try:
        return UserService.create_user(user)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        LOG.error("Failed to create user: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: str):
    """Delete a user."""
    try:
        success = UserService.delete_user(user_id)
        if not success:
            raise HTTPException(status_code=404, detail=f"User with ID '{user_id}' not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        LOG.error("Failed to delete user: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Notification Endpoints
# ============================================================================

@app.get("/notifications", response_model=List[Notification])
def get_notifications():
    """Get all notifications."""
    try:
        return NotificationService.get_notifications()
    except Exception as e:
        LOG.error("Failed to get notifications: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Reports Endpoints
# ============================================================================

@app.get("/reports/dashboard", response_model=DashboardMetrics)
def get_dashboard_metrics():
    """Get dashboard metrics."""
    try:
        metrics = ReportingService.get_dashboard_metrics()
        return DashboardMetrics(**metrics)
    except Exception as e:
        LOG.error("Failed to get dashboard metrics: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/warehouse/floor-map", response_model=FloorMap)
def get_floor_map():
    """Get warehouse floor map."""
    try:
        return ReportingService.get_floor_map()
    except Exception as e:
        LOG.error("Failed to get floor map: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# Health Check
# ============================================================================

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "business-logic-layer",
        "version": "1.0.0",
    }
