from __future__ import annotations

from datetime import datetime

from PySide6 import QtCore, QtWidgets

from ..models import InventoryAdjustment, InventoryItem
from ..utils import create_table_widget, populate_table_rows, show_error_message
from .base_page import BasePage


class InventoryAdjustmentDialog(QtWidgets.QDialog):
    def __init__(self, parent: QtWidgets.QWidget | None = None, *, sku: str | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Adjust Inventory")
        self._build_ui()
        if sku:
            self.sku_field.setText(sku)

    def _build_ui(self) -> None:
        layout = QtWidgets.QFormLayout(self)

        self.sku_field = QtWidgets.QLineEdit()
        self.delta_field = QtWidgets.QSpinBox()
        self.delta_field.setRange(-10_000, 10_000)
        self.reason_field = QtWidgets.QLineEdit()
        self.user_field = QtWidgets.QLineEdit()

        layout.addRow("SKU", self.sku_field)
        layout.addRow("Adjustment (+/-)", self.delta_field)
        layout.addRow("Reason", self.reason_field)
        layout.addRow("Performed By", self.user_field)

        button_box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)  # type: ignore[arg-type]
        button_box.rejected.connect(self.reject)  # type: ignore[arg-type]
        layout.addRow(button_box)

    def get_adjustment(self) -> InventoryAdjustment | None:
        if self.exec() != QtWidgets.QDialog.Accepted:
            return None
        sku = self.sku_field.text().strip()
        reason = self.reason_field.text().strip() or "Manual adjustment"
        performed_by = self.user_field.text().strip() or "Unknown"
        if not sku:
            QtWidgets.QMessageBox.warning(self, "Invalid Input", "SKU is required.")
            return None
        delta = int(self.delta_field.value())
        if delta == 0:
            QtWidgets.QMessageBox.warning(self, "Invalid Input", "Adjustment must be non-zero.")
            return None
        return InventoryAdjustment(
            sku=sku,
            delta=delta,
            reason=reason,
            performed_by=performed_by,
            performed_at=datetime.utcnow(),
        )


class InventoryPage(BasePage):
    """Page that surfaces stock levels and adjustments."""

    def __init__(self, context, parent=None):
        super().__init__(context, parent, title="Inventory Overview")
        self._inventory: list[InventoryItem] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        top_bar = QtWidgets.QHBoxLayout()
        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Filter by SKU, product name, or location...")
        self.search_field.textChanged.connect(self._apply_filter)  # type: ignore[arg-type]
        top_bar.addWidget(self.search_field)

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)  # type: ignore[arg-type]
        top_bar.addWidget(self.refresh_button)

        layout.addLayout(top_bar)

        self.table = create_table_widget(
            ["SKU", "Product", "Location", "On Hand", "Reserved", "Available", "Batch", "Expires"]
        )
        layout.addWidget(self.table)

        button_layout = QtWidgets.QHBoxLayout()
        self.adjust_button = QtWidgets.QPushButton("Adjust Inventory")
        self.adjust_button.clicked.connect(self._adjust_inventory)  # type: ignore[arg-type]
        button_layout.addWidget(self.adjust_button)
        button_layout.addStretch(1)
        layout.addLayout(button_layout)

    def refresh(self) -> None:
        try:
            self._inventory = self.context.services.inventory.get_inventory()
            self._apply_filter()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to load inventory.", str(exc))

    def _apply_filter(self) -> None:
        term = self.search_field.text().strip().lower()
        if term:
            filtered = [
                item
                for item in self._inventory
                if term in item.product.sku.lower()
                or term in item.product.name.lower()
                or term in (item.location or "").lower()
            ]
        else:
            filtered = self._inventory

        rows = []
        for item in filtered:
            expires = item.expiration_date.strftime("%Y-%m-%d") if item.expiration_date else "-"
            rows.append(
                (
                    item.product.sku,
                    item.product.name,
                    item.location,
                    item.quantity_on_hand,
                    item.quantity_reserved,
                    item.available_quantity,
                    item.batch_number or "-",
                    expires,
                )
            )
        populate_table_rows(self.table, rows)

    def _get_selected_item(self) -> InventoryItem | None:
        indexes = self.table.selectionModel().selectedRows()
        if not indexes:
            return None
        row = indexes[0].row()
        sku_item = self.table.item(row, 0)
        if not sku_item:
            return None
        sku = sku_item.text()
        for item in self._inventory:
            if item.product.sku == sku:
                return item
        return None

    def _adjust_inventory(self) -> None:
        item = self._get_selected_item()
        dialog = InventoryAdjustmentDialog(self, sku=item.product.sku if item else None)
        adjustment = dialog.get_adjustment()
        if not adjustment:
            return
        try:
            updated_item = self.context.services.inventory.adjust_inventory(adjustment)
            self._inventory = [
                updated_item if inv_item.product.sku == updated_item.product.sku else inv_item
                for inv_item in self._inventory
            ]
            self._apply_filter()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to adjust inventory.", str(exc))

