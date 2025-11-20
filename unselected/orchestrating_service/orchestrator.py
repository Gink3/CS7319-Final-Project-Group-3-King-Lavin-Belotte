"""Orchestration logic for coordinating multiple microservices."""

import logging
from typing import Any, Optional

from fastapi import HTTPException

from .clients import (
    LogicServiceClient,
    InventoryServiceClient,
    OrderServiceClient,
    NotificationServiceClient,
    ReportsServiceClient,
    UserServiceClient,
    AuthServiceClient,
    ServiceClientError,
)

LOG = logging.getLogger(__name__)


class Orchestrator:
    """Orchestrates calls to multiple microservices and aggregates responses."""

    def __init__(
        self,
        logic_client: LogicServiceClient,
        inventory_client: InventoryServiceClient,
        order_client: OrderServiceClient,
        notification_client: NotificationServiceClient,
        reports_client: ReportsServiceClient,
        user_client: UserServiceClient,
        auth_client: AuthServiceClient,
    ):
        self.logic_client = logic_client
        self.inventory_client = inventory_client
        self.order_client = order_client
        self.notification_client = notification_client
        self.reports_client = reports_client
        self.user_client = user_client
        self.auth_client = auth_client

    # ============================================================================
    # Product Operations
    # ============================================================================

    async def get_products(self, include_inactive: bool = False) -> list[dict]:
        """Get all products from Logic Service."""
        try:
            return await self.logic_client.get_products(include_inactive=include_inactive)
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for products: {e}. Returning empty list.")
            return []  # Return empty list if Logic Service is not available

    async def create_product(self, product_data: dict) -> dict:
        """Create a product via Logic Service."""
        try:
            return await self.logic_client.create_product(product_data)
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for creating product: {e}")
            raise HTTPException(status_code=503, detail="Product service is not available")

    async def update_product(self, sku: str, product_data: dict) -> dict:
        """Update a product via Logic Service."""
        try:
            return await self.logic_client.update_product(sku, product_data)
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for updating product: {e}")
            raise HTTPException(status_code=503, detail="Product service is not available")

    async def delete_product(self, sku: str) -> None:
        """Archive a product via Logic Service."""
        try:
            await self.logic_client.delete_product(sku)
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for deleting product: {e}")
            raise HTTPException(status_code=503, detail="Product service is not available")

    # ============================================================================
    # Inventory Operations
    # ============================================================================

    async def get_inventory(self) -> list[dict]:
        """Get inventory from Inventory Service."""
        try:
            return await self.inventory_client.get_inventory()
        except ServiceClientError as e:
            LOG.error(f"Failed to get inventory: {e}")
            raise

    async def adjust_inventory(self, adjustment_data: dict) -> dict:
        """Adjust inventory via Inventory Service."""
        try:
            return await self.inventory_client.adjust_inventory(adjustment_data)
        except ServiceClientError as e:
            LOG.error(f"Failed to adjust inventory: {e}")
            raise

    async def create_inventory_item(self, item_data: dict) -> dict:
        """Create a new inventory item via Inventory Service."""
        try:
            return await self.inventory_client.create_inventory_item(item_data)
        except ServiceClientError as e:
            LOG.error(f"Failed to create inventory item: {e}")
            raise

    async def delete_inventory_item(self, item_id: int) -> None:
        """Delete an inventory item via Inventory Service."""
        try:
            await self.inventory_client.delete_inventory_item(item_id)
        except ServiceClientError as e:
            LOG.error(f"Failed to delete inventory item: {e}")
            raise

    async def get_stock_alerts(self) -> list[dict]:
        """Get stock alerts from Inventory Service."""
        try:
            return await self.inventory_client.get_stock_alerts()
        except ServiceClientError as e:
            LOG.error(f"Failed to get stock alerts: {e}")
            raise

    # ============================================================================
    # Order Operations
    # ============================================================================

    async def get_orders(self, order_type: Optional[str] = None) -> list[dict]:
        """Get orders from Order Service."""
        try:
            return await self.order_client.get_orders(order_type=order_type)
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for orders: {e}. Returning empty list.")
            return []  # Return empty list if Logic Service is not available

    async def create_order(self, order_data: dict) -> dict:
        """Create an order via Order Service."""
        try:
            return await self.order_client.create_order(order_data)
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for creating order: {e}")
            raise HTTPException(status_code=503, detail="Order service is not available")

    async def update_order_status(self, order_id: str, status: str) -> dict:
        """Update order status via Order Service."""
        try:
            return await self.order_client.update_order_status(order_id, status)
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for updating order: {e}")
            raise HTTPException(status_code=503, detail="Order service is not available")

    # ============================================================================
    # User Operations
    # ============================================================================

    async def get_users(self) -> list[dict]:
        """Get users from User Service (via Logic Service) or Auth Service as fallback."""
        try:
            return await self.user_client.get_users()
        except ServiceClientError as e:
            LOG.warning(f"Logic Service unavailable for users: {e}. Trying Auth Service...")
            # Fallback to Auth Service if Logic Service is unavailable
            try:
                return await self.auth_client.get_users()
            except ServiceClientError as auth_error:
                LOG.warning(f"Auth Service also unavailable: {auth_error}. Returning empty list.")
                return []  # Return empty list if both services are unavailable

    # ============================================================================
    # Authentication Operations
    # ============================================================================

    async def get_auth_users(self) -> list[dict]:
        """Get all users from Auth Service."""
        try:
            return await self.auth_client.get_users()
        except ServiceClientError as e:
            LOG.error(f"Failed to get auth users: {e}")
            raise

    async def get_auth_user(self, user_id: str) -> dict:
        """Get user by user_id from Auth Service."""
        try:
            return await self.auth_client.get_user(user_id)
        except ServiceClientError as e:
            LOG.error(f"Failed to get auth user: {e}")
            raise

    async def get_auth_user_by_username(self, username: str) -> dict:
        """Get user by username from Auth Service."""
        try:
            return await self.auth_client.get_user_by_username(username)
        except ServiceClientError as e:
            LOG.error(f"Failed to get auth user by username: {e}")
            raise

    async def create_auth_user(self, user_data: dict) -> dict:
        """Create a new user via Auth Service."""
        try:
            return await self.auth_client.create_user(user_data)
        except ServiceClientError as e:
            LOG.error(f"Failed to create auth user: {e}")
            raise

    async def update_auth_user(self, user_id: str, user_data: dict) -> dict:
        """Update an existing user via Auth Service."""
        try:
            return await self.auth_client.update_user(user_id, user_data)
        except ServiceClientError as e:
            LOG.error(f"Failed to update auth user: {e}")
            raise

    async def delete_auth_user(self, user_id: str) -> None:
        """Delete a user via Auth Service."""
        try:
            await self.auth_client.delete_user(user_id)
        except ServiceClientError as e:
            LOG.error(f"Failed to delete auth user: {e}")
            raise

    async def login(self, login_data: dict) -> dict:
        """Authenticate user login via Auth Service."""
        try:
            return await self.auth_client.login(login_data)
        except ServiceClientError as e:
            LOG.error(f"Failed to login: {e}")
            raise

    async def get_roles(self) -> dict:
        """Get all available roles from Auth Service."""
        try:
            return await self.auth_client.get_roles()
        except ServiceClientError as e:
            LOG.error(f"Failed to get roles: {e}")
            raise

    # ============================================================================
    # Notification Operations
    # ============================================================================

    async def get_notifications(self) -> list[dict]:
        """Get notifications from Notification Service."""
        try:
            return await self.notification_client.get_notifications()
        except ServiceClientError as e:
            LOG.error(f"Failed to get notifications: {e}")
            raise

    # ============================================================================
    # Reports Operations
    # ============================================================================

    async def get_dashboard_metrics(self) -> dict:
        """Get dashboard metrics from Reports Service."""
        try:
            return await self.reports_client.get_dashboard_metrics()
        except ServiceClientError as e:
            LOG.error(f"Failed to get dashboard metrics: {e}")
            raise

    async def get_floor_map(self) -> dict:
        """Get warehouse floor map from Reports Service."""
        try:
            return await self.reports_client.get_floor_map()
        except ServiceClientError as e:
            LOG.error(f"Failed to get floor map: {e}")
            raise

    # ============================================================================
    # Composite Operations (Orchestration)
    # ============================================================================

    async def get_dashboard_data(self) -> dict:
        """
        Orchestrate multiple service calls to build dashboard data.
        Aggregates data from Reports, Inventory, and Notification services.
        """
        try:
            # Call multiple services in parallel
            import asyncio
            
            metrics_task = self.get_dashboard_metrics()
            alerts_task = self.get_stock_alerts()
            notifications_task = self.get_notifications()
            
            metrics, alerts, notifications = await asyncio.gather(
                metrics_task,
                alerts_task,
                notifications_task,
                return_exceptions=True
            )
            
            # Handle partial failures gracefully
            if isinstance(metrics, Exception):
                LOG.warning(f"Failed to get metrics: {metrics}")
                metrics = {}
            if isinstance(alerts, Exception):
                LOG.warning(f"Failed to get alerts: {alerts}")
                alerts = []
            if isinstance(notifications, Exception):
                LOG.warning(f"Failed to get notifications: {notifications}")
                notifications = []
            
            return {
                "metrics": metrics,
                "alerts": alerts,
                "notifications": notifications,
            }
        except Exception as e:
            LOG.error(f"Failed to orchestrate dashboard data: {e}")
            raise

    async def get_reports_data(self) -> dict:
        """
        Orchestrate multiple service calls to build reports data.
        Aggregates data from Reports Service.
        """
        try:
            import asyncio
            
            metrics_task = self.get_dashboard_metrics()
            floor_map_task = self.get_floor_map()
            
            metrics, floor_map = await asyncio.gather(
                metrics_task,
                floor_map_task,
                return_exceptions=True
            )
            
            # Handle partial failures gracefully
            if isinstance(metrics, Exception):
                LOG.warning(f"Failed to get metrics: {metrics}")
                metrics = {}
            if isinstance(floor_map, Exception):
                LOG.warning(f"Failed to get floor map: {floor_map}")
                floor_map = {}
            
            return {
                "metrics": metrics,
                "floor_map": floor_map,
            }
        except Exception as e:
            LOG.error(f"Failed to orchestrate reports data: {e}")
            raise

