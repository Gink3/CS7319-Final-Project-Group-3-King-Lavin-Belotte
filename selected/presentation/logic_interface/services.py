"""Concrete implementations of Logic Interface service interfaces.

These services make direct API calls to the Business Logic Layer and provide
in-process procedure calls to the Presentation Layer.
"""

from __future__ import annotations

import logging
from typing import Any, List, Optional

import requests

from .config import LogicInterfaceConfig
from .interfaces import (
    IAccountingService,
    IApprovalService,
    IInventoryService,
    ILogicInterfaceServices,
    INotificationService,
    IOrderService,
    IProductService,
    IReportingService,
    IUserService,
)
from ..models import (
    InventoryAdjustment,
    InventoryItem,
    NotificationMessage,
    Order,
    Product,
    StockAlert,
    UserAccount,
)

LOG = logging.getLogger(__name__)


class BusinessLogicAPIError(Exception):
    """Raised when the Business Logic API returns an error."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class BaseService:
    """Base class for services that make API calls to Business Logic Layer."""

    def __init__(self, config: LogicInterfaceConfig):
        self._base_url = config.business_logic_api_url.rstrip("/")
        self._timeout = config.request_timeout
        self._session = requests.Session()

    def _request(
        self,
        method: str,
        path: str,
        params: Optional[dict] = None,
        json: Optional[dict] = None,
    ) -> Any:
        """Make an HTTP request to the Business Logic API."""
        url = f"{self._base_url}{path}"
        LOG.debug("Sending %s request to %s", method, url)

        try:
            response = self._session.request(
                method=method,
                url=url,
                params=params,
                json=json,
                timeout=self._timeout,
            )
            response.raise_for_status()
            
            # Handle 204 No Content responses (common for DELETE operations)
            if response.status_code == 204:
                return None
            
            # Only try to parse JSON if there's content
            content = response.text.strip()
            if not content:
                return None
            
            return response.json()
        except requests.HTTPError as e:
            status_code = e.response.status_code if e.response else None
            error_text = e.response.text if e.response else str(e)
            
            # Try to extract detailed error message from JSON response
            detail_message = error_text
            if e.response:
                try:
                    error_json = e.response.json()
                    if isinstance(error_json, dict):
                        detail = error_json.get("detail")
                        if detail:
                            if isinstance(detail, str):
                                detail_message = detail
                            elif isinstance(detail, list):
                                # Validation errors
                                detail_message = "; ".join(
                                    f"{err.get('loc', [])}: {err.get('msg', '')}" 
                                    for err in detail if isinstance(err, dict)
                                )
                except (ValueError, KeyError):
                    pass  # Use original error_text if JSON parsing fails
            
            LOG.error(
                "%s %s failed with status %s: %s", method, url, status_code or "unknown", detail_message
            )
            raise BusinessLogicAPIError(
                f"{method} {url} failed: {detail_message}", status_code=status_code
            ) from e
        except requests.RequestException as e:
            LOG.error("Request to %s failed: %s", url, str(e))
            raise BusinessLogicAPIError(f"Request failed: {str(e)}") from e


class ProductService(IProductService, BaseService):
    """Concrete implementation of product service."""

    def __init__(self, config: LogicInterfaceConfig):
        BaseService.__init__(self, config)

    def get_products(self, include_inactive: bool = False) -> List[Product]:
        """Get all products."""
        try:
            params = {"include_inactive": str(include_inactive).lower()} if include_inactive else None
            products_data = self._request("GET", "/products", params=params)
            if not isinstance(products_data, list):
                products_data = []
            
            result = []
            for product_data in products_data:
                if isinstance(product_data, dict):
                    result.append(
                        Product(
                            sku=str(product_data.get("sku", product_data.get("id", ""))),
                            name=product_data.get("name", product_data.get("product_name", "")),
                            description=product_data.get("description", product_data.get("product_desc", "")),
                            category=product_data.get("category", ""),
                            unit_price=float(product_data.get("unit_price", 0.0)),
                            vendor=product_data.get("vendor", ""),
                            is_active=bool(product_data.get("is_active", True)),
                        )
                    )
                else:
                    result.append(product_data)
            return result
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /products endpoint not found, returning empty list")
                return []
            LOG.error("Failed to get products: %s", e)
            return []

    def create_product(self, product: Product) -> Product:
        """Create a new product."""
        try:
            product_data = {
                "sku": product.sku,
                "name": product.name,
                "description": product.description,
                "category": product.category,
                "unit_price": product.unit_price,
                "vendor": product.vendor,
                "is_active": product.is_active,
            }
            result = self._request("POST", "/products", json=product_data)
            if isinstance(result, dict):
                return Product(
                    sku=str(result.get("sku", "")),
                    name=result.get("name", ""),
                    description=result.get("description", ""),
                    category=result.get("category", ""),
                    unit_price=float(result.get("unit_price", 0.0)),
                    vendor=result.get("vendor", ""),
                    is_active=bool(result.get("is_active", True)),
                )
            return result
        except BusinessLogicAPIError as e:
            LOG.error("Failed to create product: %s", e)
            raise RuntimeError(f"Failed to create product: {e}") from e

    def update_product(self, product: Product) -> Product:
        """Update an existing product."""
        try:
            product_data = {
                "sku": product.sku,
                "name": product.name,
                "description": product.description,
                "category": product.category,
                "unit_price": product.unit_price,
                "vendor": product.vendor,
                "is_active": product.is_active,
            }
            result = self._request("PUT", f"/products/{product.sku}", json=product_data)
            if isinstance(result, dict):
                return Product(
                    sku=str(result.get("sku", "")),
                    name=result.get("name", ""),
                    description=result.get("description", ""),
                    category=result.get("category", ""),
                    unit_price=float(result.get("unit_price", 0.0)),
                    vendor=result.get("vendor", ""),
                    is_active=bool(result.get("is_active", True)),
                )
            return result
        except BusinessLogicAPIError as e:
            LOG.error("Failed to update product: %s", e)
            raise RuntimeError(f"Failed to update product: {e}") from e

    def archive_product(self, sku: str) -> None:
        """Archive/deactivate a product."""
        try:
            self._request("DELETE", f"/products/{sku}")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("Product %s not found for archiving", sku)
                return
            LOG.error("Failed to archive product: %s", e)
            raise RuntimeError(f"Failed to archive product: {e}") from e


class InventoryService(IInventoryService, BaseService):
    """Concrete implementation of inventory service."""

    def __init__(self, config: LogicInterfaceConfig):
        BaseService.__init__(self, config)

    def get_inventory(self) -> List[InventoryItem]:
        """Get all inventory items."""
        try:
            items_data = self._request("GET", "/inventory")
            if not isinstance(items_data, list):
                items_data = []
            
            result = []
            for item_data in items_data:
                if isinstance(item_data, dict):
                    product_data = item_data.get("product", {})
                    if not isinstance(product_data, dict):
                        product_data = {}
                    
                    from datetime import datetime
                    expiration = item_data.get("expiration_date")
                    expiration_dt = None
                    if expiration:
                        if isinstance(expiration, str):
                            expiration_dt = datetime.fromisoformat(expiration)
                        else:
                            expiration_dt = expiration
                    
                    product = Product(
                        sku=str(product_data.get("sku", "")),
                        name=product_data.get("name", ""),
                        description=product_data.get("description", ""),
                        category=product_data.get("category", ""),
                        unit_price=float(product_data.get("unit_price", 0.0)),
                        vendor=product_data.get("vendor", ""),
                        is_active=bool(product_data.get("is_active", True)),
                    )
                    result.append(
                        InventoryItem(
                            product=product,
                            quantity_on_hand=int(item_data.get("quantity_on_hand", 0)),
                            quantity_reserved=int(item_data.get("quantity_reserved", 0)),
                            location=item_data.get("location", "N/A"),
                            batch_number=item_data.get("batch_number"),
                            expiration_date=expiration_dt,
                        )
                    )
                else:
                    result.append(item_data)
            return result
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /inventory endpoint not found, returning empty list")
                return []
            LOG.error("Failed to get inventory: %s", e)
            return []

    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryItem:
        """Adjust inventory quantity."""
        try:
            adjustment_data = {
                "sku": adjustment.sku,
                "delta": adjustment.delta,
                "reason": adjustment.reason,
                "performed_by": adjustment.performed_by,
                "performed_at": adjustment.performed_at.isoformat(),
            }
            result = self._request("POST", "/inventory/adjust", json=adjustment_data)
            if isinstance(result, dict):
                product_data = result.get("product", {})
                product = Product(
                    sku=str(product_data.get("sku", "")),
                    name=product_data.get("name", ""),
                    description=product_data.get("description", ""),
                    category=product_data.get("category", ""),
                    unit_price=float(product_data.get("unit_price", 0.0)),
                    vendor=product_data.get("vendor", ""),
                    is_active=bool(product_data.get("is_active", True)),
                )
                from datetime import datetime
                expiration = result.get("expiration_date")
                expiration_dt = None
                if expiration:
                    if isinstance(expiration, str):
                        expiration_dt = datetime.fromisoformat(expiration)
                    else:
                        expiration_dt = expiration
                
                return InventoryItem(
                    product=product,
                    quantity_on_hand=int(result.get("quantity_on_hand", 0)),
                    quantity_reserved=int(result.get("quantity_reserved", 0)),
                    location=result.get("location", "N/A"),
                    batch_number=result.get("batch_number"),
                    expiration_date=expiration_dt,
                )
            return result
        except BusinessLogicAPIError as e:
            LOG.error("Failed to adjust inventory: %s (status: %s)", e, e.status_code)
            # Extract the actual error message from the API error
            error_msg = str(e)
            # If the error message contains the detail, use it; otherwise use the full message
            if "failed: " in error_msg:
                # Extract the part after "failed: "
                error_msg = error_msg.split("failed: ", 1)[1]
            raise RuntimeError(f"Failed to adjust inventory: {error_msg}") from e

    def get_stock_alerts(self) -> List[StockAlert]:
        """Get stock alerts."""
        try:
            alerts_data = self._request("GET", "/inventory/alerts")
            if not isinstance(alerts_data, list):
                alerts_data = []
            
            result = []
            for alert_data in alerts_data:
                if isinstance(alert_data, dict):
                    from ..models.inventory import StockAlertLevel
                    result.append(
                        StockAlert(
                            sku=alert_data.get("sku", ""),
                            message=alert_data.get("message", ""),
                            level=StockAlertLevel(alert_data.get("level", "info")),
                            current_quantity=int(alert_data.get("current_quantity", 0)),
                            reorder_point=int(alert_data.get("reorder_point", 0)),
                        )
                    )
                else:
                    result.append(alert_data)
            return result
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /inventory/alerts endpoint not found, returning empty list")
                return []
            LOG.error("Failed to get stock alerts: %s", e)
            return []


class OrderService(IOrderService, BaseService):
    """Concrete implementation of order service."""

    def __init__(self, config: LogicInterfaceConfig):
        BaseService.__init__(self, config)

    def get_orders(self, order_type: Optional[str] = None) -> List[Order]:
        """Get all orders."""
        try:
            params = {"order_type": order_type} if order_type else None
            orders_data = self._request("GET", "/orders", params=params)
            if not isinstance(orders_data, list):
                orders_data = []
            
            result = []
            for order_data in orders_data:
                if isinstance(order_data, dict):
                    from datetime import datetime
                    from ..models.orders import OrderLine, OrderStatus, OrderType, PaymentStatus
                    
                    result.append(
                        Order(
                            order_id=str(order_data.get("order_id", "")),
                            type=OrderType(order_data.get("type", "purchase")),
                            status=OrderStatus(order_data.get("status", "draft")),
                            payment_status=PaymentStatus(order_data.get("payment_status", "unpaid")),
                            placed_at=datetime.fromisoformat(order_data.get("placed_at", "")) if order_data.get("placed_at") else datetime.now(),
                            counterparty=order_data.get("counterparty", ""),
                            lines=[
                                OrderLine(
                                    sku=line.get("sku", ""),
                                    quantity=int(line.get("quantity", 0)),
                                    unit_price=float(line.get("unit_price", 0.0)),
                                )
                                for line in order_data.get("lines", [])
                            ],
                        )
                    )
                else:
                    result.append(order_data)
            return result
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /orders endpoint not found, returning empty list")
                return []
            LOG.error("Failed to get orders: %s", e)
            return []

    def create_order(self, order: Order) -> Order:
        """Create a new order."""
        try:
            order_data = {
                "order_id": order.order_id,
                "type": order.type.value,
                "status": order.status.value,
                "payment_status": order.payment_status.value,
                "placed_at": order.placed_at.isoformat(),
                "counterparty": order.counterparty,
                "lines": [
                    {
                        "sku": line.sku,
                        "quantity": line.quantity,
                        "unit_price": line.unit_price,
                    }
                    for line in order.lines
                ],
            }
            result = self._request("POST", "/orders", json=order_data)
            if isinstance(result, dict):
                from datetime import datetime
                from ..models.orders import OrderLine, OrderStatus, OrderType, PaymentStatus
                
                return Order(
                    order_id=str(result.get("order_id", "")),
                    type=OrderType(result.get("type", "purchase")),
                    status=OrderStatus(result.get("status", "draft")),
                    payment_status=PaymentStatus(result.get("payment_status", "unpaid")),
                    placed_at=datetime.fromisoformat(result.get("placed_at", "")) if result.get("placed_at") else datetime.now(),
                    counterparty=result.get("counterparty", ""),
                    lines=[
                        OrderLine(
                            sku=line.get("sku", ""),
                            quantity=int(line.get("quantity", 0)),
                            unit_price=float(line.get("unit_price", 0.0)),
                        )
                        for line in result.get("lines", [])
                    ],
                )
            return result
        except BusinessLogicAPIError as e:
            LOG.error("Failed to create order: %s", e)
            raise RuntimeError(f"Failed to create order: {e}") from e

    def update_order_status(self, order_id: str, status: str) -> Order:
        """Update order status."""
        try:
            result = self._request("PATCH", f"/orders/{order_id}", json={"status": status})
            if isinstance(result, dict):
                from datetime import datetime
                from ..models.orders import OrderLine, OrderStatus, OrderType, PaymentStatus
                
                return Order(
                    order_id=str(result.get("order_id", "")),
                    type=OrderType(result.get("type", "purchase")),
                    status=OrderStatus(result.get("status", "draft")),
                    payment_status=PaymentStatus(result.get("payment_status", "unpaid")),
                    placed_at=datetime.fromisoformat(result.get("placed_at", "")) if result.get("placed_at") else datetime.now(),
                    counterparty=result.get("counterparty", ""),
                    lines=[
                        OrderLine(
                            sku=line.get("sku", ""),
                            quantity=int(line.get("quantity", 0)),
                            unit_price=float(line.get("unit_price", 0.0)),
                        )
                        for line in result.get("lines", [])
                    ],
                )
            return result
        except BusinessLogicAPIError as e:
            LOG.error("Failed to update order status: %s", e)
            raise RuntimeError(f"Failed to update order status: {e}") from e


class UserService(IUserService, BaseService):
    """Concrete implementation of user service."""

    def __init__(self, config: LogicInterfaceConfig):
        BaseService.__init__(self, config)

    def get_users(self) -> List[UserAccount]:
        """Get all users."""
        try:
            users_data = self._request("GET", "/users")
            if not isinstance(users_data, list):
                users_data = []
            
            result = []
            for user_data in users_data:
                if isinstance(user_data, dict):
                    from ..models.users import Role
                    # Map API role strings to presentation Role enum
                    api_role_to_presentation = {
                        "warehouse_employee": Role.WAREHOUSE_EMPLOYEE,
                        "manager": Role.WAREHOUSE_MANAGER,
                        "admin": Role.ADMIN,
                        "accountant": Role.FINANCE,
                    }
                    api_role_str = user_data.get("role", "warehouse_employee")
                    presentation_role = api_role_to_presentation.get(api_role_str, Role.WAREHOUSE_EMPLOYEE)
                    
                    result.append(
                        UserAccount(
                            user_id=str(user_data.get("user_id", "")),
                            name=user_data.get("name", ""),
                            email=user_data.get("email", ""),
                            role=presentation_role,
                            permissions=list(user_data.get("permissions", [])),
                            is_active=bool(user_data.get("is_active", True)),
                        )
                    )
                else:
                    result.append(user_data)
            return result
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /users endpoint not found, returning empty list")
                return []
            LOG.error("Failed to get users: %s", e)
            return []

    def create_user(self, user: UserAccount) -> UserAccount:
        """Create a new user."""
        try:
            # Map presentation Role enum to API role strings
            role_mapping = {
                "warehouse_employee": "warehouse_employee",
                "warehouse_manager": "manager",
                "admin": "admin",
                "finance": "accountant",
                "retailer": "warehouse_employee",  # Default to warehouse_employee
                "vendor": "warehouse_employee",  # Default to warehouse_employee
            }
            api_role = role_mapping.get(user.role.value, "warehouse_employee")
            
            user_data = {
                "user_id": user.user_id,
                "username": user.user_id,  # Use user_id as username if not provided separately
                "name": user.name,
                "email": user.email,
                "role": api_role,
                "permissions": user.permissions,
                "is_active": user.is_active,
            }
            result = self._request("POST", "/users", json=user_data)
            if isinstance(result, dict):
                from ..models.users import Role
                # Map API role back to presentation Role enum
                api_role_to_presentation = {
                    "warehouse_employee": Role.WAREHOUSE_EMPLOYEE,
                    "manager": Role.WAREHOUSE_MANAGER,
                    "admin": Role.ADMIN,
                    "accountant": Role.FINANCE,
                }
                api_role_str = result.get("role", "warehouse_employee")
                presentation_role = api_role_to_presentation.get(api_role_str, Role.WAREHOUSE_EMPLOYEE)
                
                return UserAccount(
                    user_id=str(result.get("user_id", "")),
                    name=result.get("name", ""),
                    email=result.get("email", ""),
                    role=presentation_role,
                    permissions=list(result.get("permissions", [])),
                    is_active=bool(result.get("is_active", True)),
                )
            return user
        except BusinessLogicAPIError as e:
            LOG.error("Failed to create user: %s (status: %s)", e, e.status_code)
            error_msg = str(e)
            if "failed: " in error_msg:
                error_msg = error_msg.split("failed: ", 1)[1]
            raise RuntimeError(f"Failed to create user: {error_msg}") from e

    def delete_user(self, user_id: str) -> None:
        """Delete a user."""
        try:
            self._request("DELETE", f"/users/{user_id}")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                raise RuntimeError(f"User with ID '{user_id}' not found") from e
            LOG.error("Failed to delete user: %s (status: %s)", e, e.status_code)
            error_msg = str(e)
            if "failed: " in error_msg:
                error_msg = error_msg.split("failed: ", 1)[1]
            raise RuntimeError(f"Failed to delete user: {error_msg}") from e


class NotificationService(INotificationService, BaseService):
    """Concrete implementation of notification service."""

    def __init__(self, config: LogicInterfaceConfig):
        BaseService.__init__(self, config)

    def get_notifications(self) -> List[NotificationMessage]:
        """Get all notifications."""
        try:
            notifications_data = self._request("GET", "/notifications")
            if not isinstance(notifications_data, list):
                notifications_data = []
            
            result = []
            for notification_data in notifications_data:
                if isinstance(notification_data, dict):
                    from datetime import datetime
                    from ..models.notifications import NotificationType
                    
                    # Safely convert notification type using the helper method
                    notification_type_str = notification_data.get("notification_type", "system")
                    notification_type = NotificationType.from_string(notification_type_str)
                    
                    result.append(
                        NotificationMessage(
                            notification_id=str(notification_data.get("notification_id", "")),
                            notification_type=notification_type,
                            title=notification_data.get("title", ""),
                            body=notification_data.get("body", ""),
                            created_at=datetime.fromisoformat(notification_data.get("created_at", "")) if notification_data.get("created_at") else datetime.now(),
                            read=bool(notification_data.get("read", False)),
                        )
                    )
                else:
                    result.append(notification_data)
            return result
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /notifications endpoint not found, returning empty list")
                return []
            LOG.error("Failed to get notifications: %s", e)
            return []


class ReportingService(IReportingService, BaseService):
    """Concrete implementation of reporting service."""

    def __init__(self, config: LogicInterfaceConfig):
        BaseService.__init__(self, config)

    def get_dashboard_metrics(self) -> dict:
        """Get dashboard metrics."""
        try:
            return self._request("GET", "/reports/dashboard")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /reports/dashboard endpoint not found, returning empty dict")
                return {}
            LOG.error("Failed to get dashboard metrics: %s", e)
            return {}

    def get_floor_map(self) -> dict:
        """Get warehouse floor map."""
        try:
            return self._request("GET", "/warehouse/floor-map")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /warehouse/floor-map endpoint not found, returning empty dict")
                return {"zones": []}
            LOG.error("Failed to get floor map: %s", e)
            return {"zones": []}


class ApprovalService(IApprovalService, BaseService):
    """Concrete implementation of approval service."""

    def __init__(self, config: LogicInterfaceConfig, order_service: OrderService):
        BaseService.__init__(self, config)
        self._order_service = order_service

    def approve_order(self, order_id: str, approved_by: str) -> Order:
        """Approve an order."""
        # For now, this is a wrapper around update_order_status
        # In a full implementation, this would call a specific approval endpoint
        return self._order_service.update_order_status(order_id, "approved")

    def reject_order(self, order_id: str, rejected_by: str, reason: str) -> Order:
        """Reject an order."""
        # For now, this is a wrapper around update_order_status
        # In a full implementation, this would call a specific rejection endpoint
        return self._order_service.update_order_status(order_id, "rejected")


class AccountingService(IAccountingService, BaseService):
    """Concrete implementation of accounting service."""

    def __init__(self, config: LogicInterfaceConfig):
        BaseService.__init__(self, config)

    def get_financial_summary(self) -> dict:
        """Get financial summary."""
        # This would call a specific accounting endpoint
        # For now, return empty dict as placeholder
        LOG.warning("Accounting service get_financial_summary not yet implemented")
        return {}

    def record_transaction(self, transaction_data: dict) -> dict:
        """Record a financial transaction."""
        # This would call a specific accounting endpoint
        # For now, return the input as placeholder
        LOG.warning("Accounting service record_transaction not yet implemented")
        return transaction_data


class LogicInterfaceServices(ILogicInterfaceServices):
    """Container for all Logic Interface services."""

    def __init__(self, config: LogicInterfaceConfig):
        self._config = config
        # Initialize services
        self._products = ProductService(config)
        self._inventory = InventoryService(config)
        self._orders = OrderService(config)
        self._users = UserService(config)
        self._notifications = NotificationService(config)
        self._reporting = ReportingService(config)
        self._approvals = ApprovalService(config, self._orders)
        self._accounting = AccountingService(config)

    @property
    def products(self) -> IProductService:
        return self._products

    @property
    def inventory(self) -> IInventoryService:
        return self._inventory

    @property
    def orders(self) -> IOrderService:
        return self._orders

    @property
    def users(self) -> IUserService:
        return self._users

    @property
    def notifications(self) -> INotificationService:
        return self._notifications

    @property
    def reporting(self) -> IReportingService:
        return self._reporting

    @property
    def approvals(self) -> IApprovalService:
        return self._approvals

    @property
    def accounting(self) -> IAccountingService:
        return self._accounting
