from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from ..utils import show_error_message
from .base_page import BasePage


class FloorMapPage(BasePage):
    """Visualizes storage zones and SKU placement."""

    def __init__(self, context, parent=None):
        super().__init__(context, parent, title="Warehouse Floor Map")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        self.tree = QtWidgets.QTreeWidget()
        self.tree.setHeaderLabels(["Zone / SKU", "Capacity", "Occupied"])
        layout.addWidget(self.tree)

        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)  # type: ignore[arg-type]
        layout.addWidget(self.refresh_button, alignment=QtCore.Qt.AlignRight)

    def refresh(self) -> None:
        try:
            floor_map = self.context.services.reporting.get_floor_map()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to load floor map.", str(exc))
            return

        self.tree.clear()
        for zone in floor_map.get("zones", []):
            zone_item = QtWidgets.QTreeWidgetItem(
                [
                    zone.get("name", "Unnamed"),
                    str(zone.get("capacity", "-")),
                    str(zone.get("occupied", "-")),
                ]
            )
            for sku in zone.get("skus", []):
                sku_item = QtWidgets.QTreeWidgetItem([sku, "-", "-"])
                zone_item.addChild(sku_item)
            zone_item.setExpanded(True)
            self.tree.addTopLevelItem(zone_item)

