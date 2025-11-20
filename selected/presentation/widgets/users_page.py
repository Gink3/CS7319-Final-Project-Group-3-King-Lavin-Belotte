from __future__ import annotations

from PySide6 import QtCore, QtWidgets

from ..models import UserAccount
from ..models.users import Role
from ..utils import create_table_widget, populate_table_rows, show_error_message
from .base_page import BasePage


class UserDialog(QtWidgets.QDialog):
    """Dialog for creating a new user."""

    def __init__(self, parent: QtWidgets.QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Add New User")
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QFormLayout(self)

        self.user_id_field = QtWidgets.QLineEdit()
        self.name_field = QtWidgets.QLineEdit()
        self.email_field = QtWidgets.QLineEdit()
        self.role_combo = QtWidgets.QComboBox()
        # Map API roles to presentation roles
        self.role_combo.addItems([
            "warehouse_employee",
            "manager",
            "admin",
            "accountant"
        ])
        self.active_checkbox = QtWidgets.QCheckBox("Active")
        self.active_checkbox.setChecked(True)

        layout.addRow("User ID", self.user_id_field)
        layout.addRow("Name", self.name_field)
        layout.addRow("Email", self.email_field)
        layout.addRow("Role", self.role_combo)
        layout.addRow("", self.active_checkbox)

        button_box = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)  # type: ignore[arg-type]
        button_box.rejected.connect(self.reject)  # type: ignore[arg-type]
        layout.addRow(button_box)

    def get_user(self) -> UserAccount | None:
        if self.exec() != QtWidgets.QDialog.Accepted:
            return None
        user_id = self.user_id_field.text().strip()
        name = self.name_field.text().strip()
        if not user_id:
            QtWidgets.QMessageBox.warning(self, "Invalid Input", "User ID is required.")
            return None
        if not name:
            QtWidgets.QMessageBox.warning(self, "Invalid Input", "Name is required.")
            return None
        
        email = self.email_field.text().strip()
        role_str = self.role_combo.currentText()
        # Map API role strings to presentation Role enum
        role_mapping = {
            "warehouse_employee": Role.WAREHOUSE_EMPLOYEE,
            "manager": Role.WAREHOUSE_MANAGER,
            "admin": Role.ADMIN,
            "accountant": Role.FINANCE,
        }
        role = role_mapping.get(role_str, Role.WAREHOUSE_EMPLOYEE)
        is_active = self.active_checkbox.isChecked()
        
        return UserAccount(
            user_id=user_id,
            name=name,
            email=email,
            role=role,
            permissions=[],
            is_active=is_active,
        )


class UsersPage(BasePage):
    """Page for viewing user accounts and permissions."""

    def __init__(self, context, parent=None):
        super().__init__(context, parent, title="User Directory")
        self._users: list[UserAccount] = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QtWidgets.QVBoxLayout(self)

        button_layout = QtWidgets.QHBoxLayout()
        self.add_user_button = QtWidgets.QPushButton("Add User")
        self.add_user_button.clicked.connect(self._add_user)  # type: ignore[arg-type]
        self.delete_user_button = QtWidgets.QPushButton("Delete User")
        self.delete_user_button.clicked.connect(self._delete_user)  # type: ignore[arg-type]
        button_layout.addWidget(self.add_user_button)
        button_layout.addWidget(self.delete_user_button)
        button_layout.addStretch(1)
        layout.addLayout(button_layout)

        self.table = create_table_widget(["Name", "Email", "Role", "Active", "Permissions"])
        layout.addWidget(self.table)

        bottom_layout = QtWidgets.QHBoxLayout()
        self.refresh_button = QtWidgets.QPushButton("Refresh")
        self.refresh_button.clicked.connect(self.refresh)  # type: ignore[arg-type]
        bottom_layout.addStretch(1)
        bottom_layout.addWidget(self.refresh_button)
        layout.addLayout(bottom_layout)

    def _add_user(self) -> None:
        dialog = UserDialog(self)
        user = dialog.get_user()
        if not user:
            return
        try:
            created_user = self.context.services.users.create_user(user)
            self._users.append(created_user)
            self.refresh()
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to create user.", str(exc))

    def _get_selected_user(self) -> UserAccount | None:
        """Get the currently selected user from the table."""
        current_row = self.table.currentRow()
        if current_row >= 0 and current_row < len(self._users):
            return self._users[current_row]
        return None

    def _delete_user(self) -> None:
        """Delete the selected user."""
        user = self._get_selected_user()
        if not user:
            QtWidgets.QMessageBox.information(self, "No Selection", "Please select a user to delete.")
            return
        
        # Confirm deletion
        reply = QtWidgets.QMessageBox.question(
            self,
            "Confirm Delete",
            f"Are you sure you want to delete user '{user.name}' (ID: {user.user_id})?\n\nThis action cannot be undone.",
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No,
            QtWidgets.QMessageBox.No,
        )
        
        if reply != QtWidgets.QMessageBox.Yes:
            return
        
        try:
            self.context.services.users.delete_user(user.user_id)
            # Remove from local list
            self._users = [u for u in self._users if u.user_id != user.user_id]
            self.refresh()
            QtWidgets.QMessageBox.information(self, "Success", f"User '{user.name}' has been deleted.")
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to delete user.", str(exc))

    def refresh(self) -> None:
        try:
            self._users = self.context.services.users.get_users()
            rows = [
                (
                    user.name,
                    user.email,
                    user.role.name.title(),
                    "Yes" if user.is_active else "No",
                    ", ".join(user.permissions),
                )
                for user in self._users
            ]
            populate_table_rows(self.table, rows)
        except Exception as exc:  # pylint: disable=broad-except
            show_error_message(self, "Failed to load users.", str(exc))

