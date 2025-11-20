from __future__ import annotations

import uuid
from datetime import datetime

from PySide6 import QtCore, QtWidgets

from ..models import Order, OrderStatus, OrderType, OrderLine, PaymentStatus
from ..utils import create_table_widget, populate_table_rows, show_error_message
from .base_page import BasePage


class CreateOrderDialog(QtWidgets.QDialog):
    """Dialog for creating a new order with SKU, quantity, and counterparty."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Create New Order")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QFormLayout(self)

        self.sku_field = QtWidgets.QLineEdit()
        self.sku_field.setPlaceholderText("Enter product SKU")
        self.quantity_field = QtWidgets.QSpinBox()
        self.quantity_field.setMinimum(1)
        self.quantity_field.setMaximum(10_000)
        self.quantity_field.setValue(1)
        self.counterparty_field = QtWidgets.QLineEdit()
        self.counterparty_field.setPlaceholderText("Enter counterparty name (optional)")

        layout.addRow("SKU", self.sku_field)
        layout.addRow("Quantity", self.quantity_field)
        layout.addRow("Counterparty", self.counterparty_field)

        button_box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)  # type: ignore[arg-type]
        button_box.rejected.connect(self.reject)  # type: ignore[arg-type]
        layout.addRow(button_box)

    def get_order_data(self) -> tuple[str, int, str] | None:
        """Get SKU, quantity, and counterparty from the dialog."""
        if self.exec() != QtWidgets.QDialog.Accepted:
            return None
        sku = self.sku_field.text().strip()
        if not sku:
            QtWidgets.QMessageBox.warning(self, "Invalid Input", "SKU is required.")
            return None
        quantity = int(self.quantity_field.value())
        if quantity <= 0:
            QtWidgets.QMessageBox.warning(self, "Invalid Input", "Quantity must be greater than 0.")
            return None
        counterparty = self.counterparty_field.text().strip()
        return (sku, quantity, counterparty)


class OrderStatusDialog(QtWidgets.QDialog):
    def __init__(self, parent: QtWidgets.QWidget | None, order: Order) -> None:
        super().__init__(parent)
        self.order = order
        self.setWindowTitle(f"Update Order {order.order_id[:8]} Status")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        self.status_combo = QtWidgets.QComboBox()
        # Only show "approved" and "fulfilled" as options
        self.status_combo.addItem("Approved", OrderStatus.APPROVED.value)
        self.status_combo.addItem("Fulfilled", OrderStatus.FULFILLED.value)
        
        # Set current selection if it's already approved or fulfilled
        current_index = self.status_combo.findData(self.order.status.value)
        if current_index >= 0:
            self.status_combo.setCurrentIndex(current_index)
        else:
            # Default to approved if current status is not one of the options
            self.status_combo.setCurrentIndex(0)
        
        layout.addWidget(self.status_combo)

        button_box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)  # type: ignore[arg-type]
        button_box.rejected.connect(self.reject)  # type: ignore[arg-type]
        layout.addWidget(button_box)

    def get_status(self) -> str | None:
        if self.exec() != QtWidgets.QDialog.Accepted:
            return None
        return str(self.status_combo.currentData())


class OrdersPage(BasePage):
    """Page displaying sales and purchase order workflows."""

    def __init__(self, context, parent=None):
        super().__init__(context, parent, title="Order Management")
        self._orders: list[Order] = []
        self._build_ui()

    def _build_ui(self) -> None:
        main_layout = QtWidgets.QVBoxLayout(self)

        filter_layout = QtWidgets.QHBoxLayout()
        filter_layout.addWidget(QtWidgets.QLabel("Order Type:"))

        self.type_filter = QtWidgets.QComboBox()
        self.type_filter.addItem("All", "")
        for order_type in OrderType:
            self.type_filter.addItem(order_type.name.title(), order_type.value)
        self.type_filter.currentIndexChanged.connect(self.refresh)  # type: ignore[arg-type]
        filter_layout.addWidget(self.type_filter)

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)  # type: ignore[arg-type]
        filter_layout.addWidget(self.refresh_button)

        filter_layout.addStretch(1)
        main_layout.addLayout(filter_layout)

        splitter = QtWidgets.QSplitter(QtCore.Qt.Vertical)

        self.table = create_table_widget(
            ["Order ID", "Type", "Status", "Payment", "Counterparty", "Placed At", "Total Amount"]
        )
        self.table.itemSelectionChanged.connect(self._update_details)  # type: ignore[arg-type]
        splitter.addWidget(self.table)

        self.details_text = QtWidgets.QTextEdit()
        self.details_text.setReadOnly(True)
        splitter.addWidget(self.details_text)

        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        main_layout.addWidget(splitter)

        button_layout = QtWidgets.QHBoxLayout()
        self.create_order_button = QtWidgets.QPushButton("Create Order")
        self.create_order_button.clicked.connect(self._create_order)  # type: ignore[arg-type]
        self.status_button = QtWidgets.QPushButton("Update Status")
        self.status_button.clicked.connect(self._change_status)  # type: ignore[arg-type]
        button_layout.addWidget(self.create_order_button)
        button_layout.addWidget(self.status_button)
        button_layout.addStretch(1)
        main_layout.addLayout(button_layout)

    def refresh(self) -> None:
        try:
            order_type = self.type_filter.currentData()
            order_type_value = str(order_type) if order_type else None
            self._orders = self.context.services.orders.get_orders(order_type_value)
            self._populate_orders()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to load orders.", str(exc))

    def _populate_orders(self) -> None:
        rows = []
        for order in self._orders:
            rows.append(
                (
                    order.order_id[:8],
                    order.type.name.title(),
                    order.status.name.title(),
                    order.payment_status.name.title(),
                    order.counterparty,
                    order.placed_at.strftime("%Y-%m-%d"),
                    f"${order.total_amount:,.2f}",
                )
            )
        populate_table_rows(self.table, rows)
        self.details_text.clear()

    def _get_selected_order(self) -> Order | None:
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return None
        row = indexes[0].row()
        order_id_item = self.table.item(row, 0)
        if not order_id_item:
            return None
        short_id = order_id_item.text()
        for order in self._orders:
            if order.order_id.startswith(short_id):
                return order
        return None

    def _update_details(self) -> None:
        order = self._get_selected_order()
        if not order:
            self.details_text.clear()
            return
        lines = [f"{line.quantity} x {line.sku} @ ${line.unit_price:,.2f}" for line in order.lines]
        details = [
            f"Order ID: {order.order_id}",
            f"Type: {order.type.name.title()}",
            f"Status: {order.status.name.title()}",
            f"Payment Status: {order.payment_status.name.title()}",
            f"Counterparty: {order.counterparty}",
            f"Placed At: {order.placed_at.strftime('%Y-%m-%d %H:%M')}",
            f"Total Amount: ${order.total_amount:,.2f}",
            "",
            "Lines:",
            *lines,
        ]
        self.details_text.setPlainText("\n".join(details))

    def _create_order(self) -> None:
        """Create a new order with SKU, quantity, and counterparty."""
        dialog = CreateOrderDialog(self)
        order_data = dialog.get_order_data()
        if not order_data:
            return
        
        sku, quantity, counterparty = order_data
        
        try:
            # Get product to retrieve unit_price
            products = self.context.services.products.get_products()
            product = next((p for p in products if p.sku == sku), None)
            
            if not product:
                show_error_message(self, "Product Not Found", f"Product with SKU '{sku}' not found.")
                return
            
            # Generate order ID
            order_id = f"ORD-{uuid.uuid4().hex[:8].upper()}"
            
            # Create order with default values
            order = Order(
                order_id=order_id,
                type=OrderType.PURCHASE,  # Default to purchase order
                status=OrderStatus.DRAFT,
                payment_status=PaymentStatus.UNPAID,
                placed_at=datetime.now(),
                counterparty=counterparty,  # Use counterparty from dialog
                lines=[
                    OrderLine(
                        sku=sku,
                        quantity=quantity,
                        unit_price=product.unit_price,
                    )
                ],
            )
            
            # Create the order
            created_order = self.context.services.orders.create_order(order)
            self._orders.append(created_order)
            self._populate_orders()
            success_msg = f"Order {created_order.order_id} created successfully.\n\n"
            success_msg += f"Product: {product.name}\n"
            success_msg += f"Quantity: {quantity}\n"
            success_msg += f"Unit Price: ${product.unit_price:,.2f}\n"
            success_msg += f"Total: ${created_order.total_amount:,.2f}"
            if counterparty:
                success_msg += f"\nCounterparty: {counterparty}"
            QtWidgets.QMessageBox.information(self, "Success", success_msg)
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to create order.", str(exc))

    def _change_status(self) -> None:
        order = self._get_selected_order()
        if not order:
            QtWidgets.QMessageBox.information(self, "No Selection", "Select an order first.")
            return
        dialog = OrderStatusDialog(self, order)
        status = dialog.get_status()
        if not status or status == order.status.value:
            return
        try:
            updated = self.context.services.orders.update_order_status(order.order_id, status)
            self._orders = [updated if o.order_id == updated.order_id else o for o in self._orders]
            self._populate_orders()
            self._update_details()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to update order status.", str(exc))

