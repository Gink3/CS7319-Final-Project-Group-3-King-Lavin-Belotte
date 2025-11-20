"""Authentication repository for database access - Query layer."""

import sqlite3
import os
from typing import List, Optional
from pathlib import Path

from ..models.auth_model import User, Role


class AuthRepository:
    """Repository for authentication data access - Query layer."""

    def __init__(self, db_path: Optional[str] = None):
        """Initialize repository with database path."""
        if db_path is None:
            # Default to auth.db in the repositories directory
            repo_dir = Path(__file__).parent
            db_path = str(repo_dir / "auth.db")
        self.db_path = db_path

    def _get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def get_all(self) -> List[User]:
        """Get all users."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT u.*, GROUP_CONCAT(up.permission) as permissions 
            FROM users u 
            LEFT JOIN user_permissions up ON u.user_id = up.user_id 
            GROUP BY u.id
            ORDER BY u.username
        """)

        rows = cursor.fetchall()
        conn.close()

        users = []
        for row in rows:
            permissions = []
            perms_value = row["permissions"]
            if perms_value:  # permissions column from GROUP_CONCAT (can be None if no permissions)
                permissions = perms_value.split(",")

            users.append(User(
                id=row["id"],
                user_id=row["user_id"] or "",
                username=row["username"] or "",
                name=row["name"] or "",
                email=row["email"] or "",
                role=Role(row["role"]) if row["role"] else Role.WAREHOUSE_EMPLOYEE,
                permissions=permissions,
                is_active=bool(row["is_active"]) if row["is_active"] is not None else True,
            ))
        return users

    def get_by_id(self, user_id: int) -> Optional[User]:
        """Get user by database ID."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT u.*, GROUP_CONCAT(up.permission) as permissions 
            FROM users u 
            LEFT JOIN user_permissions up ON u.user_id = up.user_id 
            WHERE u.id = ?
            GROUP BY u.id
        """, (user_id,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        permissions = []
        perms_value = row["permissions"]
        if perms_value:  # Can be None if no permissions
            permissions = perms_value.split(",")

        return User(
            id=row["id"],
            user_id=row["user_id"] or "",
            username=row["username"] or "",
            name=row["name"] or "",
            email=row["email"] or "",
            role=Role(row["role"]) if row["role"] else Role.WAREHOUSE_EMPLOYEE,
            permissions=permissions,
            is_active=bool(row["is_active"]) if row["is_active"] is not None else True,
        )

    def get_by_user_id(self, user_id: str) -> Optional[User]:
        """Get user by user_id."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT u.*, GROUP_CONCAT(up.permission) as permissions 
            FROM users u 
            LEFT JOIN user_permissions up ON u.user_id = up.user_id 
            WHERE u.user_id = ?
            GROUP BY u.id
        """, (user_id,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        permissions = []
        perms_value = row["permissions"]
        if perms_value:  # Can be None if no permissions
            permissions = perms_value.split(",")

        return User(
            id=row["id"],
            user_id=row["user_id"] or "",
            username=row["username"] or "",
            name=row["name"] or "",
            email=row["email"] or "",
            role=Role(row["role"]) if row["role"] else Role.WAREHOUSE_EMPLOYEE,
            permissions=permissions,
            is_active=bool(row["is_active"]) if row["is_active"] is not None else True,
        )

    def get_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT u.*, GROUP_CONCAT(up.permission) as permissions 
            FROM users u 
            LEFT JOIN user_permissions up ON u.user_id = up.user_id 
            WHERE u.username = ?
            GROUP BY u.id
        """, (username,))

        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        permissions = []
        perms_value = row["permissions"]
        if perms_value:  # Can be None if no permissions
            permissions = perms_value.split(",")

        return User(
            id=row["id"],
            user_id=row["user_id"] or "",
            username=row["username"] or "",
            name=row["name"] or "",
            email=row["email"] or "",
            role=Role(row["role"]) if row["role"] else Role.WAREHOUSE_EMPLOYEE,
            permissions=permissions,
            is_active=bool(row["is_active"]) if row["is_active"] is not None else True,
        )

    def create(self, user: User) -> User:
        """Create a new user."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Insert user
            cursor.execute("""
                INSERT INTO users (user_id, username, name, email, role, is_active)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                user.user_id,
                user.username,
                user.name,
                user.email,
                user.role.value,
                1 if user.is_active else 0,
            ))

            # Insert permissions
            for permission in user.permissions:
                cursor.execute("""
                    INSERT INTO user_permissions (user_id, permission)
                    VALUES (?, ?)
                """, (user.user_id, permission))

            conn.commit()
            user_id = cursor.lastrowid
            conn.close()

            user.id = user_id
            return user
        except sqlite3.IntegrityError as e:
            conn.rollback()
            conn.close()
            if "UNIQUE constraint failed" in str(e):
                if "user_id" in str(e):
                    raise ValueError(f"User ID '{user.user_id}' already exists")
                elif "username" in str(e):
                    raise ValueError(f"Username '{user.username}' already exists")
            raise ValueError(f"Failed to create user: {e}") from e

    def update(self, user_id: str, user: User) -> Optional[User]:
        """Update an existing user."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                UPDATE users 
                SET username = ?, name = ?, email = ?, role = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """, (
                user.username,
                user.name,
                user.email,
                user.role.value,
                1 if user.is_active else 0,
                user_id,
            ))

            # Update permissions - delete old ones and insert new ones
            cursor.execute("DELETE FROM user_permissions WHERE user_id = ?", (user_id,))
            for permission in user.permissions:
                cursor.execute("""
                    INSERT INTO user_permissions (user_id, permission)
                    VALUES (?, ?)
                """, (user_id, permission))

            conn.commit()
            updated = cursor.rowcount > 0
            conn.close()

            if not updated:
                return None

            return self.get_by_user_id(user_id)
        except sqlite3.IntegrityError as e:
            conn.rollback()
            conn.close()
            if "UNIQUE constraint failed" in str(e):
                if "username" in str(e):
                    raise ValueError(f"Username '{user.username}' already exists")
            raise ValueError(f"Failed to update user: {e}") from e

    def delete(self, user_id: str) -> bool:
        """Delete a user and their permissions."""
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # Delete user permissions first
            cursor.execute("DELETE FROM user_permissions WHERE user_id = ?", (user_id,))
            # Delete user
            cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
            conn.commit()
            deleted = cursor.rowcount > 0
            conn.close()
            return deleted
        except sqlite3.Error as e:
            conn.rollback()
            conn.close()
            raise ValueError(f"Failed to delete user: {e}") from e

