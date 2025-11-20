from __future__ import annotations

from dataclasses import replace

from PySide6 import QtCore, QtWidgets

from ..models import Product
from ..utils import create_table_widget, populate_table_rows, show_error_message
from .base_page import BasePage


class ProductDialog(QtWidgets.QDialog):
    """Dialog for creating or editing a product."""

    def __init__(self, parent: QtWidgets.QWidget | None = None, *, product: Product | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Edit Product" if product else "Add Product")
        self.product = product
        self._build_ui()
        if product:
            self._populate(product)

    def _build_ui(self) -> None:
        layout = QtWidgets.QFormLayout(self)

        self.sku_field = QtWidgets.QLineEdit()
        self.name_field = QtWidgets.QLineEdit()
        self.description_field = QtWidgets.QTextEdit()
        self.category_field = QtWidgets.QLineEdit()
        self.price_field = QtWidgets.QDoubleSpinBox()
        self.price_field.setMinimum(0.0)
        self.price_field.setMaximum(1_000_000.0)
        self.price_field.setDecimals(2)
        self.vendor_field = QtWidgets.QLineEdit()
        self.active_checkbox = QtWidgets.QCheckBox("Active")
        self.active_checkbox.setChecked(True)

        layout.addRow("SKU", self.sku_field)
        layout.addRow("Name", self.name_field)
        layout.addRow("Description", self.description_field)
        layout.addRow("Category", self.category_field)
        layout.addRow("Unit Price", self.price_field)
        layout.addRow("Vendor", self.vendor_field)
        layout.addRow("", self.active_checkbox)

        button_box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)  # type: ignore[arg-type]
        button_box.rejected.connect(self.reject)  # type: ignore[arg-type]
        layout.addRow(button_box)

    def _populate(self, product: Product) -> None:
        self.sku_field.setText(product.sku)
        self.sku_field.setDisabled(True)
        self.name_field.setText(product.name)
        self.description_field.setPlainText(product.description)
        self.category_field.setText(product.category)
        self.price_field.setValue(product.unit_price)
        self.vendor_field.setText(product.vendor)
        self.active_checkbox.setChecked(product.is_active)

    def get_product(self) -> Product | None:
        if self.exec() != QtWidgets.QDialog.Accepted:
            return None
        sku = self.sku_field.text().strip()
        name = self.name_field.text().strip()
        if not sku or not name:
            QtWidgets.QMessageBox.warning(self, "Invalid Input", "SKU and Name are required.")
            return None
        description = self.description_field.toPlainText().strip()
        category = self.category_field.text().strip()
        unit_price = float(self.price_field.value())
        vendor = self.vendor_field.text().strip()
        is_active = self.active_checkbox.isChecked()
        return Product(
            sku=sku,
            name=name,
            description=description,
            category=category,
            unit_price=unit_price,
            vendor=vendor,
            is_active=is_active,
        )


class ProductsPage(BasePage):
    """Page for viewing and editing products."""

    def __init__(self, context, parent=None):
        super().__init__(context, parent, title="Product Catalog")
        self._products: list[Product] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        search_layout = QtWidgets.QHBoxLayout()
        self.search_field = QtWidgets.QLineEdit()
        self.search_field.setPlaceholderText("Search by SKU, name, or vendor...")
        self.search_field.textChanged.connect(self._apply_filter)  # type: ignore[arg-type]
        search_layout.addWidget(self.search_field)

        self.show_inactive_checkbox = QtWidgets.QCheckBox("Include inactive")
        self.show_inactive_checkbox.stateChanged.connect(self.refresh)  # type: ignore[arg-type]
        search_layout.addWidget(self.show_inactive_checkbox)
        layout.addLayout(search_layout)

        self.table = create_table_widget(["SKU", "Name", "Category", "Vendor", "Price", "Active"])
        layout.addWidget(self.table)

        button_layout = QtWidgets.QHBoxLayout()
        self.add_button = QtWidgets.QPushButton("Add Product")
        self.edit_button = QtWidgets.QPushButton("Edit")
        self.archive_button = QtWidgets.QPushButton("Archive")

        self.add_button.clicked.connect(self._add_product)  # type: ignore[arg-type]
        self.edit_button.clicked.connect(self._edit_product)  # type: ignore[arg-type]
        self.archive_button.clicked.connect(self._archive_product)  # type: ignore[arg-type]

        button_layout.addWidget(self.add_button)
        button_layout.addWidget(self.edit_button)
        button_layout.addWidget(self.archive_button)
        button_layout.addStretch(1)

        layout.addLayout(button_layout)

    def refresh(self) -> None:
        try:
            include_inactive = self.show_inactive_checkbox.isChecked()
            self._products = self.context.services.products.get_products(include_inactive=include_inactive)
            self._apply_filter()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to load products.", str(exc))

    # --- Internal operations ------------------------------------------------------
    def _apply_filter(self) -> None:
        term = self.search_field.text().strip().lower()
        if term:
            filtered = [
                product
                for product in self._products
                if term in product.sku.lower()
                or term in product.name.lower()
                or term in product.vendor.lower()
            ]
        else:
            filtered = self._products

        rows = [
            (
                product.sku,
                product.name,
                product.category,
                product.vendor,
                f"${product.unit_price:,.2f}",
                "Yes" if product.is_active else "No",
            )
            for product in filtered
        ]
        populate_table_rows(self.table, rows)

    def _get_selected_product(self) -> Product | None:
        selected_indexes = self.table.selectionModel().selectedRows()
        if not selected_indexes:
            return None
        row = selected_indexes[0].row()
        sku_item = self.table.item(row, 0)
        if not sku_item:
            return None
        sku = sku_item.text()
        for product in self._products:
            if product.sku == sku:
                return product
        return None

    def _add_product(self) -> None:
        dialog = ProductDialog(self)
        product = dialog.get_product()
        if not product:
            return
        try:
            created = self.context.services.products.create_product(product)
            self._products.append(created)
            self._apply_filter()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to create product.", str(exc))

    def _edit_product(self) -> None:
        product = self._get_selected_product()
        if not product:
            QtWidgets.QMessageBox.information(self, "No Selection", "Select a product to edit.")
            return
        dialog = ProductDialog(self, product=product)
        updated = dialog.get_product()
        if not updated:
            return
        try:
            saved = self.context.services.products.update_product(updated)
            self._products = [
                saved if existing.sku == saved.sku else existing for existing in self._products
            ]
            self._apply_filter()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to update product.", str(exc))

    def _archive_product(self) -> None:
        product = self._get_selected_product()
        if not product:
            QtWidgets.QMessageBox.information(self, "No Selection", "Select a product to archive.")
            return
        if QtWidgets.QMessageBox.question(
            self,
            "Confirm Archive",
            f"Archive {product.name}?",
        ) != QtWidgets.QMessageBox.Yes:
            return
        try:
            self.context.services.products.archive_product(product.sku)
            self._products = [
                replace(existing, is_active=False) if existing.sku == product.sku else existing
                for existing in self._products
            ]
            self._apply_filter()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to archive product.", str(exc))

