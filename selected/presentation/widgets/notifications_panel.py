from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from ..models import NotificationMessage
from ..utils import show_error_message


class NotificationsDock(QtWidgets.QDockWidget):
    """Dockable widget displaying recent system notifications."""

    def __init__(self, context, parent=None):
        super().__init__("Notifications", parent)
        self.context = context
        self.setAllowedAreas(QtCore.Qt.LeftDockWidgetArea | QtCore.Qt.RightDockWidgetArea)
        self._build_ui()

    def _build_ui(self) -> None:
        container = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(container)

        self.list_widget = QtWidgets.QListWidget()
        layout.addWidget(self.list_widget)

        button_layout = QtWidgets.QHBoxLayout()
        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)  # type: ignore[arg-type]
        button_layout.addWidget(self.refresh_button)
        button_layout.addStretch(1)
        layout.addLayout(button_layout)

        self.setWidget(container)

    def refresh(self) -> None:
        try:
            notifications = self.context.services.notifications.get_notifications()[:20]
            self._populate(notifications)
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to load notifications.", str(exc))

    def _populate(self, notifications: list[NotificationMessage]) -> None:
        self.list_widget.clear()
        for message in notifications:
            text = f"[{message.notification_type.name.title()}] {message.title} — {message.created_at:%Y-%m-%d %H:%M}"
            item = QtWidgets.QListWidgetItem(text)
            if not message.read:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            self.list_widget.addItem(item)

