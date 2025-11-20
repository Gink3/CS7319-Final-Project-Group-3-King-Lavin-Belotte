from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import List, Optional

import requests

from ..core.config import AppConfig
from ..models import (
    InventoryAdjustment,
    InventoryItem,
    NotificationMessage,
    Order,
    Product,
    StockAlert,
    UserAccount,
)
from .mock_data import MockDataStore

LOG = logging.getLogger(__name__)


class LogicAPIError(RuntimeError):
    """Raised when the logic service returns an error response."""


@dataclass(slots=True)
class LogicAPIClient:
    """HTTP client for communicating with the logic layer service."""

    base_url: str
    timeout: float = 10.0
    session: requests.Session = field(default_factory=requests.Session)

    @classmethod
    def from_config(cls, config: AppConfig) -> "LogicAPIClient":
        if not config.logic_service_base_url:
            raise ValueError("logic_service_base_url must be configured to use LogicAPIClient")
        return cls(base_url=config.logic_service_base_url.rstrip("/"), timeout=config.request_timeout_seconds)

    # --- Products -----------------------------------------------------------------
    def get_products(self, include_inactive: bool = False) -> List[Product]:
        response = self._request(
            "GET",
            "/products",
            params={"include_inactive": str(include_inactive).lower()},
        )
        return [self._deserialize_product(item) for item in response]

    def create_product(self, product: Product) -> Product:
        payload = self._serialize_product(product)
        response = self._request("POST", "/products", json=payload)
        return self._deserialize_product(response)

    def update_product(self, product: Product) -> Product:
        payload = self._serialize_product(product)
        response = self._request("PUT", f"/products/{product.sku}", json=payload)
        return self._deserialize_product(response)

    def archive_product(self, sku: str) -> None:
        self._request("DELETE", f"/products/{sku}")

    # --- Inventory ----------------------------------------------------------------
    def get_inventory(self) -> List[InventoryItem]:
        response = self._request("GET", "/inventory")
        return [self._deserialize_inventory_item(item) for item in response]

    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryItem:
        payload = {
            "sku": adjustment.sku,
            "delta": adjustment.delta,
            "reason": adjustment.reason,
            "performed_by": adjustment.performed_by,
            "performed_at": adjustment.performed_at.isoformat(),
        }
        response = self._request("POST", "/inventory/adjust", json=payload)
        return self._deserialize_inventory_item(response)

    def get_stock_alerts(self) -> List[StockAlert]:
        response = self._request("GET", "/inventory/alerts")
        return [self._deserialize_stock_alert(item) for item in response]

    # --- Orders -------------------------------------------------------------------
    def get_orders(self, order_type: Optional[str] = None) -> List[Order]:
        params = {"order_type": order_type} if order_type else None
        response = self._request("GET", "/orders", params=params)
        return [self._deserialize_order(item) for item in response]

    def create_order(self, order: Order) -> Order:
        payload = self._serialize_order(order)
        response = self._request("POST", "/orders", json=payload)
        return self._deserialize_order(response)

    def update_order_status(self, order_id: str, status: str) -> Order:
        response = self._request("PATCH", f"/orders/{order_id}", json={"status": status})
        return self._deserialize_order(response)

    # --- Users --------------------------------------------------------------------
    def get_users(self) -> List[UserAccount]:
        response = self._request("GET", "/users")
        return [self._deserialize_user(item) for item in response]

    # --- Notifications ------------------------------------------------------------
    def get_notifications(self) -> List[NotificationMessage]:
        response = self._request("GET", "/notifications")
        return [self._deserialize_notification(item) for item in response]

    # --- Reports and Analytics ----------------------------------------------------
    def get_dashboard_metrics(self) -> dict:
        return self._request("GET", "/reports/dashboard")

    def get_floor_map(self) -> dict:
        return self._request("GET", "/warehouse/floor-map")

    # --- Helpers ------------------------------------------------------------------
    def _request(
        self,
        method: str,
        path: str,
        params: Optional[dict] = None,
        json: Optional[dict] = None,
    ) -> dict | list:
        url = f"{self.base_url}{path}"
        LOG.debug("Sending %s request to %s", method, url)
        response = self.session.request(
            method=method,
            url=url,
            params=params,
            json=json,
            timeout=self.timeout,
        )
        if not response.ok:
            raise LogicAPIError(f"{method} {url} failed with status {response.status_code}: {response.text}")
        return response.json()

    # --- Serialization helpers ----------------------------------------------------
    def _serialize_product(self, product: Product) -> dict:
        return {
            "sku": product.sku,
            "name": product.name,
            "description": product.description,
            "category": product.category,
            "unit_price": product.unit_price,
            "vendor": product.vendor,
            "is_active": product.is_active,
        }

    def _deserialize_product(self, payload: dict) -> Product:
        return Product(
            sku=payload["sku"],
            name=payload["name"],
            description=payload.get("description", ""),
            category=payload.get("category", ""),
            unit_price=float(payload.get("unit_price", 0.0)),
            vendor=payload.get("vendor", ""),
            is_active=payload.get("is_active", True),
        )

    def _deserialize_inventory_item(self, payload: dict) -> InventoryItem:
        product = self._deserialize_product(payload["product"])
        expiration = payload.get("expiration_date")
        expiration_dt = None
        if expiration:
            from datetime import datetime

            expiration_dt = datetime.fromisoformat(expiration)
        return InventoryItem(
            product=product,
            quantity_on_hand=int(payload.get("quantity_on_hand", 0)),
            quantity_reserved=int(payload.get("quantity_reserved", 0)),
            location=payload.get("location", "N/A"),
            batch_number=payload.get("batch_number"),
            expiration_date=expiration_dt,
        )

    def _deserialize_stock_alert(self, payload: dict) -> StockAlert:
        from ..models.inventory import StockAlertLevel

        return StockAlert(
            sku=payload["sku"],
            message=payload["message"],
            level=StockAlertLevel(payload.get("level", "info")),
            current_quantity=int(payload.get("current_quantity", 0)),
            reorder_point=int(payload.get("reorder_point", 0)),
        )

    def _serialize_order(self, order: Order) -> dict:
        return {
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

    def _deserialize_order(self, payload: dict) -> Order:
        from datetime import datetime

        from ..models.orders import OrderLine, OrderStatus, OrderType, PaymentStatus

        return Order(
            order_id=str(payload["order_id"]),
            type=OrderType(payload["type"]),
            status=OrderStatus(payload["status"]),
            payment_status=PaymentStatus(payload.get("payment_status", "unpaid")),
            placed_at=datetime.fromisoformat(payload["placed_at"]),
            counterparty=payload.get("counterparty", ""),
            lines=[
                OrderLine(
                    sku=line["sku"],
                    quantity=int(line["quantity"]),
                    unit_price=float(line["unit_price"]),
                )
                for line in payload.get("lines", [])
            ],
        )

    def _deserialize_user(self, payload: dict) -> UserAccount:
        from ..models.users import Role

        return UserAccount(
            user_id=str(payload["user_id"]),
            name=payload.get("name", ""),
            email=payload.get("email", ""),
            role=Role(payload["role"]),
            permissions=list(payload.get("permissions", [])),
            is_active=payload.get("is_active", True),
        )

    def _deserialize_notification(self, payload: dict) -> NotificationMessage:
        from datetime import datetime

        from ..models.notifications import NotificationType

        # Safely convert notification type using the helper method
        notification_type_str = payload.get("notification_type", "system")
        notification_type = NotificationType.from_string(notification_type_str)

        return NotificationMessage(
            notification_id=str(payload["notification_id"]),
            notification_type=notification_type,
            title=payload.get("title", ""),
            body=payload.get("body", ""),
            created_at=datetime.fromisoformat(payload["created_at"]),
            read=payload.get("read", False),
        )


@dataclass(slots=True)
class MockLogicAPIClient(LogicAPIClient):
    """In-memory implementation of the logic API for development and demos."""

    data_store: MockDataStore | None = None

    def __post_init__(self) -> None:  # type: ignore[override]
        if not self.base_url:
            # Provide a placeholder base URL to satisfy parent expectations.
            self.base_url = "https://mock-logic-service.local"
        if self.data_store is None:
            self.data_store = MockDataStore.bootstrap()

    # Override network call to use mock data ----------------------------------------
    def _request(self, method: str, path: str, params: Optional[dict] = None, json: Optional[dict] = None):
        raise NotImplementedError("MockLogicAPIClient does not perform HTTP requests")

    # Provide direct implementations that leverage the mock store -------------------
    def get_products(self, include_inactive: bool = False) -> List[Product]:
        assert self.data_store is not None
        products = self.data_store.get_products()
        if include_inactive:
            return products
        return [product for product in products if product.is_active]

    def create_product(self, product: Product) -> Product:
        assert self.data_store is not None
        return self.data_store.create_product(product)

    def update_product(self, product: Product) -> Product:
        assert self.data_store is not None
        return self.data_store.update_product(product)

    def archive_product(self, sku: str) -> None:
        assert self.data_store is not None
        self.data_store.archive_product(sku)

    def get_inventory(self) -> List[InventoryItem]:
        assert self.data_store is not None
        return self.data_store.get_inventory()

    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryItem:
        assert self.data_store is not None
        return self.data_store.adjust_inventory(adjustment)

    def get_stock_alerts(self) -> List[StockAlert]:
        assert self.data_store is not None
        return self.data_store.get_stock_alerts()

    def get_orders(self, order_type: Optional[str] = None) -> List[Order]:
        assert self.data_store is not None
        orders = self.data_store.get_orders()
        if order_type:
            return [order for order in orders if order.type.value == order_type]
        return orders

    def create_order(self, order: Order) -> Order:
        assert self.data_store is not None
        return self.data_store.create_order(order)

    def update_order_status(self, order_id: str, status: str) -> Order:
        assert self.data_store is not None
        return self.data_store.update_order_status(order_id, status)

    def get_users(self) -> List[UserAccount]:
        assert self.data_store is not None
        return self.data_store.get_users()

    def get_notifications(self) -> List[NotificationMessage]:
        assert self.data_store is not None
        return self.data_store.get_notifications()

    def get_dashboard_metrics(self) -> dict:
        assert self.data_store is not None
        return self.data_store.get_dashboard_metrics()

    def get_floor_map(self) -> dict:
        assert self.data_store is not None
        return self.data_store.get_floor_map()

