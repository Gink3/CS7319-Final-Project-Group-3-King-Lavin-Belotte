from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

from PySide6 import QtCore, QtGui, QtWidgets

from ..core.app_context import AppContext
from ..utils import show_error_message
from .base_page import BasePage
from .dashboard_page import DashboardPage
from .floor_map_page import FloorMapPage
from .inventory_page import InventoryPage
from .notifications_panel import NotificationsDock
from .orders_page import OrdersPage
from .products_page import ProductsPage
from .reports_page import ReportsPage
from .users_page import UsersPage


@dataclass(slots=True)
class NavigationItem:
    title: str
    icon: QtGui.QIcon
    page: BasePage


class MainWindow(QtWidgets.QMainWindow):
    """Primary application window containing navigation and stacked content."""

    def __init__(self, context: AppContext, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.context = context
        self.setWindowTitle(context.config.app_name)
        self.resize(1200, 800)

        self._nav_items: Dict[int, NavigationItem] = {}

        self._build_ui()
        self._setup_status_bar()

        QtCore.QTimer.singleShot(0, self._initial_refresh)  # type: ignore[arg-type]

    def _build_ui(self) -> None:
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)

        layout = QtWidgets.QHBoxLayout(central_widget)

        self.nav_list = QtWidgets.QListWidget()
        self.nav_list.setFixedWidth(220)
        self.nav_list.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
        self.nav_list.currentRowChanged.connect(self._on_nav_changed)  # type: ignore[arg-type]
        layout.addWidget(self.nav_list)

        self.stack = QtWidgets.QStackedWidget()
        layout.addWidget(self.stack, stretch=1)

        self._create_pages()

        self.notifications_dock = NotificationsDock(self.context, parent=self)
        self.addDockWidget(QtCore.Qt.RightDockWidgetArea, self.notifications_dock)

    def _setup_status_bar(self) -> None:
        status = self.statusBar()
        status.showMessage("Ready")

    def _create_pages(self) -> None:
        pages: List[Tuple[str, QtGui.QIcon, BasePage]] = [
            ("Dashboard", QtGui.QIcon.fromTheme("view-dashboard"), DashboardPage(self.context)),
            ("Inventory", QtGui.QIcon.fromTheme("view-list"), InventoryPage(self.context)),
            ("Products", QtGui.QIcon.fromTheme("warehouse"), ProductsPage(self.context)),
            ("Orders", QtGui.QIcon.fromTheme("document-print"), OrdersPage(self.context)),
            ("Users", QtGui.QIcon.fromTheme("user-group"), UsersPage(self.context)),
            ("Reports", QtGui.QIcon.fromTheme("view-statistics"), ReportsPage(self.context)),
            ("Floor Map", QtGui.QIcon.fromTheme("map"), FloorMapPage(self.context)),
        ]

        for index, (title, icon, page) in enumerate(pages):
            # Fallback icon if theme lookup fails
            if icon.isNull():
                icon = self.style().standardIcon(QtWidgets.QStyle.SP_FileDialogContentsView)
            item = QtWidgets.QListWidgetItem(icon, title)
            self.nav_list.addItem(item)
            self.stack.addWidget(page)
            self._nav_items[index] = NavigationItem(title=title, icon=icon, page=page)

        self.nav_list.setCurrentRow(0)

    def _on_nav_changed(self, row: int) -> None:
        item = self._nav_items.get(row)
        if not item:
            return
        self.stack.setCurrentWidget(item.page)
        self.statusBar().showMessage(f"Viewing {item.title}")
        try:
            item.page.refresh()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, f"Failed to refresh {item.title}.", str(exc))

    def _initial_refresh(self) -> None:
        self.notifications_dock.refresh()
        current_row = self.nav_list.currentRow()
        self._on_nav_changed(current_row)

