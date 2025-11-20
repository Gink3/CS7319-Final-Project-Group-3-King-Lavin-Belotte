from __future__ import annotations

from typing import Iterable, Sequence

from PySide6 import QtGui, QtWidgets


def create_table_widget(headers: Sequence[str]) -> QtWidgets.QTableWidget:
    table = QtWidgets.QTableWidget()
    table.setColumnCount(len(headers))
    table.setHorizontalHeaderLabels(list(headers))
    table.horizontalHeader().setSectionResizeMode(QtWidgets.QHeaderView.Stretch)
    table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
    table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
    table.setSelectionMode(QtWidgets.QAbstractItemView.SingleSelection)
    table.verticalHeader().setVisible(False)
    return table


def populate_table_rows(table: QtWidgets.QTableWidget, rows: Iterable[Sequence[str]]) -> None:
    table.setRowCount(0)
    for row_index, row_data in enumerate(rows):
        table.insertRow(row_index)
        for column_index, value in enumerate(row_data):
            item = QtWidgets.QTableWidgetItem(str(value))
            item.setFlags(item.flags() ^ QtGui.Qt.ItemIsEditable)
            table.setItem(row_index, column_index, item)


def show_error_message(parent: QtWidgets.QWidget, message: str, detail: str | None = None) -> None:
    dialog = QtWidgets.QMessageBox(parent)
    dialog.setIcon(QtWidgets.QMessageBox.Critical)
    dialog.setWindowTitle("Error")
    dialog.setText(message)
    if detail:
        dialog.setDetailedText(detail)
    dialog.exec()

