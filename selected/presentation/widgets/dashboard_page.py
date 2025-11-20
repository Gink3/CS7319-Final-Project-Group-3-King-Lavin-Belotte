from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from ..models import NotificationMessage, StockAlert
from ..utils import populate_table_rows, create_table_widget, show_error_message
from .base_page import BasePage


class DashboardPage(BasePage):
    """Overview page showing KPIs, alerts, and notifications."""

    def __init__(self, context, parent=None):
        super().__init__(context, parent, title="Operations Overview")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        self.metrics_group = QtWidgets.QGroupBox("Key Metrics")
        self.metrics_layout = QtWidgets.QFormLayout(self.metrics_group)
        self.metrics_labels = {
            "inventory_value": QtWidgets.QLabel("0"),
            "total_products": QtWidgets.QLabel("0"),
            "open_orders": QtWidgets.QLabel("0"),
            "backordered_skus": QtWidgets.QLabel("0"),
            "pending_approvals": QtWidgets.QLabel("0"),
        }
        for key, label in self.metrics_labels.items():
            label.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter)
            self.metrics_layout.addRow(key.replace("_", " ").title(), label)
        layout.addWidget(self.metrics_group)

        self.alerts_group = QtWidgets.QGroupBox("Inventory Alerts")
        self.alerts_table = create_table_widget(["SKU", "Message", "Level", "Current Qty", "Reorder Point"])
        alerts_layout = QtWidgets.QVBoxLayout(self.alerts_group)
        alerts_layout.addWidget(self.alerts_table)
        layout.addWidget(self.alerts_group)

        self.notifications_group = QtWidgets.QGroupBox("Recent Notifications")
        self.notifications_table = create_table_widget(["Type", "Title", "Received"])
        notifications_layout = QtWidgets.QVBoxLayout(self.notifications_group)
        notifications_layout.addWidget(self.notifications_table)
        layout.addWidget(self.notifications_group)

        layout.addStretch(1)

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)  # type: ignore[arg-type]
        layout.addWidget(self.refresh_button, alignment=QtCore.Qt.AlignRight)

    def refresh(self) -> None:
        try:
            metrics = self.context.services.reporting.get_dashboard_metrics()
            self._update_metrics(metrics)

            alerts = self.context.services.inventory.get_stock_alerts()
            self._update_alerts(alerts)

            notifications = self.context.services.notifications.get_notifications()
            self._update_notifications(notifications[:10])
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to refresh dashboard data.", str(exc))

    def _update_metrics(self, metrics: dict) -> None:
        for key, label in self.metrics_labels.items():
            # Map API field names to dashboard keys
            if key == "inventory_value":
                # API returns 'total_inventory_value', but dashboard expects 'inventory_value'
                value = metrics.get("total_inventory_value", metrics.get("inventory_value", 0))
                label.setText(f"${value:,.2f}")
            elif key == "open_orders":
                # API returns 'pending_orders', but dashboard expects 'open_orders'
                value = metrics.get("pending_orders", metrics.get("open_orders", 0))
                label.setText(str(value))
            elif key == "backordered_skus":
                # Calculate backordered SKUs (items with 0 available quantity)
                # This is a computed metric, so we'll need to calculate it or get it from metrics
                value = metrics.get("backordered_skus", 0)
                label.setText(str(value))
            elif key == "pending_approvals":
                # This might need to be calculated from orders with pending status
                value = metrics.get("pending_approvals", 0)
                label.setText(str(value))
            else:
                value = metrics.get(key, 0)
                label.setText(str(value))

    def _update_alerts(self, alerts: list[StockAlert]) -> None:
        rows = [
            (alert.sku, alert.message, alert.level.name.title(), alert.current_quantity, alert.reorder_point)
            for alert in alerts
        ]
        populate_table_rows(self.alerts_table, rows)

    def _update_notifications(self, notifications: list[NotificationMessage]) -> None:
        rows = [
            (msg.notification_type.name.title(), msg.title, msg.created_at.strftime("%Y-%m-%d %H:%M"))
            for msg in notifications
        ]
        populate_table_rows(self.notifications_table, rows)

