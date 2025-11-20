from __future__ import annotations

import random
import uuid
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Dict, List

from ..models import (
    InventoryAdjustment,
    InventoryItem,
    NotificationMessage,
    NotificationType,
    Order,
    OrderLine,
    OrderStatus,
    OrderType,
    PaymentStatus,
    Product,
    Role,
    StockAlert,
    StockAlertLevel,
    UserAccount,
)


class MockDataStore:
    """Bootstrap data for use by the mock logic client."""

    def __init__(self) -> None:
        self.products: Dict[str, Product] = {}
        self.inventory: Dict[str, InventoryItem] = {}
        self.orders: Dict[str, Order] = {}
        self.notifications: Dict[str, NotificationMessage] = {}
        self.users: Dict[str, UserAccount] = {}
        self.adjustments: List[InventoryAdjustment] = []

    # --- Products -----------------------------------------------------------------
    def get_products(self) -> List[Product]:
        return list(self.products.values())

    def create_product(self, product: Product) -> Product:
        self.products[product.sku] = product
        if product.sku not in self.inventory:
            self.inventory[product.sku] = InventoryItem(
                product=product,
                quantity_on_hand=0,
                quantity_reserved=0,
                location="Receiving",
            )
        return product

    def update_product(self, product: Product) -> Product:
        if product.sku not in self.products:
            raise KeyError(f"Unknown SKU {product.sku}")
        self.products[product.sku] = product
        inv_item = self.inventory.get(product.sku)
        if inv_item:
            self.inventory[product.sku] = replace(inv_item, product=product)
        return product

    def archive_product(self, sku: str) -> None:
        product = self.products.get(sku)
        if not product:
            raise KeyError(f"Unknown SKU {sku}")
        self.products[sku] = replace(product, is_active=False)

    # --- Inventory ----------------------------------------------------------------
    def get_inventory(self) -> List[InventoryItem]:
        return list(self.inventory.values())

    def adjust_inventory(self, adjustment: InventoryAdjustment) -> InventoryItem:
        item = self.inventory.get(adjustment.sku)
        if not item:
            product = self.products.get(adjustment.sku)
            if not product:
                raise KeyError(f"Unknown SKU {adjustment.sku}")
            item = InventoryItem(
                product=product,
                quantity_on_hand=0,
                quantity_reserved=0,
                location="Unknown",
            )
        new_quantity = max(item.quantity_on_hand + adjustment.delta, 0)
        updated_item = replace(item, quantity_on_hand=new_quantity)
        self.inventory[adjustment.sku] = updated_item
        self.adjustments.append(adjustment)
        self._generate_stock_alert_if_needed(updated_item)
        return updated_item

    def get_stock_alerts(self) -> List[StockAlert]:
        alerts: List[StockAlert] = []
        for item in self.inventory.values():
            if item.available_quantity <= 5:
                level = StockAlertLevel.CRITICAL if item.available_quantity == 0 else StockAlertLevel.WARNING
                alerts.append(
                    StockAlert(
                        sku=item.product.sku,
                        message=f"{item.product.name} is running low",
                        level=level,
                        current_quantity=item.available_quantity,
                        reorder_point=5,
                    )
                )
        return alerts

    # --- Orders -------------------------------------------------------------------
    def get_orders(self) -> List[Order]:
        return list(self.orders.values())

    def create_order(self, order: Order) -> Order:
        if not order.order_id:
            order = replace(order, order_id=str(uuid.uuid4()))
        self.orders[order.order_id] = order
        self._record_order_notification(order)
        return order

    def update_order_status(self, order_id: str, status: str) -> Order:
        order = self.orders.get(order_id)
        if not order:
            raise KeyError(f"Unknown order {order_id}")
        new_order = replace(order, status=OrderStatus(status))
        self.orders[order_id] = new_order
        self._record_order_notification(new_order)
        return new_order

    # --- Users --------------------------------------------------------------------
    def get_users(self) -> List[UserAccount]:
        return list(self.users.values())

    # --- Notifications ------------------------------------------------------------
    def get_notifications(self) -> List[NotificationMessage]:
        return sorted(self.notifications.values(), key=lambda msg: msg.created_at, reverse=True)

    # --- Reports and Floor Map ----------------------------------------------------
    def get_dashboard_metrics(self) -> dict:
        return {
            "inventory_value": sum(item.product.unit_price * item.quantity_on_hand for item in self.inventory.values()),
            "total_products": len(self.products),
            "open_orders": sum(1 for order in self.orders.values() if order.status != OrderStatus.FULFILLED),
            "backordered_skus": sum(1 for item in self.inventory.values() if item.available_quantity == 0),
            "pending_approvals": sum(
                1 for order in self.orders.values() if order.status in {OrderStatus.DRAFT, OrderStatus.SUBMITTED}
            ),
        }

    def get_floor_map(self) -> dict:
        zones = ["Receiving", "Bulk Storage", "Forward Pick", "Packing", "Shipping"]
        return {
            "zones": [
                {
                    "name": zone,
                    "capacity": random.randint(50, 200),
                    "occupied": random.randint(10, 200),
                    "skus": [item.product.sku for item in self.inventory.values() if item.location == zone],
                }
                for zone in zones
            ]
        }

    # --- Bootstrapping ------------------------------------------------------------
    @classmethod
    def bootstrap(cls) -> "MockDataStore":
        store = cls()
        store._seed_products()
        store._seed_orders()
        store._seed_users()
        store._seed_notifications()
        return store

    def _seed_products(self) -> None:
        sample_products = [
            Product(
                sku="SKU-1001",
                name="Wireless Barcode Scanner",
                description="High-speed barcode scanner for warehouse operations.",
                category="Equipment",
                unit_price=289.99,
                vendor="ScanTech",
            ),
            Product(
                sku="SKU-2004",
                name="Heavy Duty Storage Bin",
                description="Durable stackable storage bin.",
                category="Storage",
                unit_price=24.5,
                vendor="StackRight",
            ),
            Product(
                sku="SKU-3003",
                name="Forklift Battery Pack",
                description="Replacement battery pack for forklift models X1-X3.",
                category="Equipment",
                unit_price=1299.0,
                vendor="LiftPower",
            ),
        ]
        for product in sample_products:
            self.create_product(product)

        # Seed inventory quantities
        self.inventory["SKU-1001"] = replace(
            self.inventory["SKU-1001"],
            quantity_on_hand=25,
            location="Forward Pick",
        )
        self.inventory["SKU-2004"] = replace(
            self.inventory["SKU-2004"],
            quantity_on_hand=4,
            location="Bulk Storage",
        )
        self.inventory["SKU-3003"] = replace(
            self.inventory["SKU-3003"],
            quantity_on_hand=0,
            location="Receiving",
        )

    def _seed_orders(self) -> None:
        now = datetime.utcnow()
        order_1 = Order(
            order_id=str(uuid.uuid4()),
            type=OrderType.SALES,
            status=OrderStatus.SUBMITTED,
            payment_status=PaymentStatus.UNPAID,
            placed_at=now - timedelta(days=1),
            counterparty="RetailerOne",
            lines=[
                OrderLine(sku="SKU-1001", quantity=5, unit_price=289.99),
                OrderLine(sku="SKU-2004", quantity=15, unit_price=24.5),
            ],
        )
        order_2 = Order(
            order_id=str(uuid.uuid4()),
            type=OrderType.PURCHASE,
            status=OrderStatus.APPROVED,
            payment_status=PaymentStatus.PAID,
            placed_at=now - timedelta(days=3),
            counterparty="LiftPower",
            lines=[
                OrderLine(sku="SKU-3003", quantity=10, unit_price=1299.0),
            ],
        )
        self.create_order(order_1)
        self.create_order(order_2)

    def _seed_users(self) -> None:
        sample_users = [
            UserAccount(
                user_id=str(uuid.uuid4()),
                name="Dimitri Lavin",
                email="dimitri@example.com",
                role=Role.WAREHOUSE_MANAGER,
                permissions=[
                    "inventory:read",
                    "inventory:adjust",
                    "orders:approve",
                    "products:write",
                ],
            ),
            UserAccount(
                user_id=str(uuid.uuid4()),
                name="Taylor King",
                email="taylor@example.com",
                role=Role.ADMIN,
                permissions=[
                    "users:manage",
                    "reports:view",
                    "inventory:read",
                ],
            ),
            UserAccount(
                user_id=str(uuid.uuid4()),
                name="Fred Belotte",
                email="fred@example.com",
                role=Role.ADMIN,
                permissions=[
                    "logic:manage",
                    "reports:view",
                    "products:write",
                ],
            ),
        ]
        for user in sample_users:
            self.users[user.user_id] = user

    def _seed_notifications(self) -> None:
        now = datetime.utcnow()
        alerts = [
            NotificationMessage(
                notification_id=str(uuid.uuid4()),
                notification_type=NotificationType.ALERT,
                title="Low Stock Alert",
                body="SKU-2004 has dropped below the reorder point.",
                created_at=now - timedelta(hours=2),
            ),
            NotificationMessage(
                notification_id=str(uuid.uuid4()),
                notification_type=NotificationType.APPROVAL,
                title="Purchase Order Pending Approval",
                body="PO for LiftPower requires manager approval.",
                created_at=now - timedelta(hours=4),
            ),
            NotificationMessage(
                notification_id=str(uuid.uuid4()),
                notification_type=NotificationType.SYSTEM,
                title="System Maintenance",
                body="Scheduled maintenance tonight at 10 PM.",
                created_at=now - timedelta(days=1),
            ),
        ]
        for notification in alerts:
            self.notifications[notification.notification_id] = notification

    # --- Internal helpers ---------------------------------------------------------
    def _generate_stock_alert_if_needed(self, item: InventoryItem) -> None:
        if item.available_quantity > 5:
            return
        alert = StockAlert(
            sku=item.product.sku,
            message=f"{item.product.name} available quantity is {item.available_quantity}",
            level=StockAlertLevel.WARNING if item.available_quantity > 0 else StockAlertLevel.CRITICAL,
            current_quantity=item.available_quantity,
            reorder_point=5,
        )
        notification = NotificationMessage(
            notification_id=str(uuid.uuid4()),
            notification_type=NotificationType.STOCK_ALERT,
            title="Inventory Alert",
            body=alert.message,
            created_at=datetime.utcnow(),
        )
        self.notifications[notification.notification_id] = notification

    def _record_order_notification(self, order: Order) -> None:
        notification = NotificationMessage(
            notification_id=str(uuid.uuid4()),
            notification_type=NotificationType.ORDER,
            title=f"Order {order.order_id[:8]} status update",
            body=f"Order is now {order.status.value}.",
            created_at=datetime.utcnow(),
        )
        self.notifications[notification.notification_id] = notification

