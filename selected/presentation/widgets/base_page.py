from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from ..core.app_context import AppContext


class BasePage(QtWidgets.QWidget):
    """Base class for stacked pages in the main window."""

    titleChanged = QtCore.Signal(str)

    def __init__(self, context: AppContext, parent: QtWidgets.QWidget | None = None, *, title: str) -> None:
        super().__init__(parent)
        self.context = context
        self._title = title

    @property
    def title(self) -> str:
        return self._title

    def set_title(self, title: str) -> None:
        if title != self._title:
            self._title = title
            self.titleChanged.emit(title)

    def refresh(self) -> None:
        """Called when the page becomes visible. Subclasses should override."""

