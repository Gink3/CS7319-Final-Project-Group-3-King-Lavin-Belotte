from __future__ import annotations

from collections import Counter, defaultdict

from PySide6 import QtCore, QtWidgets

from ..models import InventoryItem, Order, Product
from ..utils import create_table_widget, populate_table_rows, show_error_message
from .base_page import BasePage


class ReportsPage(BasePage):
    """Reporting summary page."""

    def __init__(self, context, parent=None):
        super().__init__(context, parent, title="Reporting & Analytics")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        self.summary_label = QtWidgets.QLabel()
        layout.addWidget(self.summary_label)

        self.category_table = create_table_widget(["Category", "Products", "Units On Hand", "Inventory Value"])
        layout.addWidget(QtWidgets.QLabel("Inventory by Category"))
        layout.addWidget(self.category_table)

        self.order_table = create_table_widget(["Status", "Count"])
        layout.addWidget(QtWidgets.QLabel("Orders by Status"))
        layout.addWidget(self.order_table)

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)  # type: ignore[arg-type]
        layout.addWidget(self.refresh_button, alignment=QtCore.Qt.AlignRight)

    def refresh(self) -> None:
        try:
            products = self.context.services.products.get_products(include_inactive=True)
            inventory = self.context.services.inventory.get_inventory()
            orders = self.context.services.orders.get_orders(None)
            self._populate_summary(products, inventory, orders)
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to load report data.", str(exc))

    def _populate_summary(self, products: list[Product], inventory: list[InventoryItem], orders: list[Order]) -> None:
        # Calculate total inventory value: sum of (quantity_on_hand * unit_price) for each item
        # This ensures value updates correctly when quantities or prices change
        total_inventory_value = sum(item.product.unit_price * item.quantity_on_hand for item in inventory)
        total_skus = len(products)
        total_orders = len(orders)
        self.summary_label.setText(
            f"Tracking {total_skus} SKUs, {total_orders} orders in system, Inventory book value ${total_inventory_value:,.2f}."
        )

        # Calculate category totals: products count, units on hand, and inventory value per category
        category_totals: dict[str, dict[str, float]] = defaultdict(lambda: {"products": set(), "units": 0, "value": 0.0})
        for item in inventory:
            bucket = category_totals[item.product.category or "Uncategorized"]
            bucket["products"].add(item.product.sku)
            bucket["units"] += item.quantity_on_hand
            # Inventory value = quantity_on_hand * unit_price
            bucket["value"] += item.product.unit_price * item.quantity_on_hand

        rows = [
            (category, len(data["products"]), int(data["units"]), f"${data['value']:,.2f}")
            for category, data in sorted(category_totals.items())
        ]
        populate_table_rows(self.category_table, rows)

        status_counter = Counter(order.status.name.title() for order in orders)
        populate_table_rows(self.order_table, status_counter.items())

