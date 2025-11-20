"""User repository for database access."""

import sqlite3
from typing import List

from api.core.database import DatabaseConnection
from .user_model import User, Role


class UserRepository:
    """Repository for user data access."""

    @staticmethod
    def get_connection() -> sqlite3.Connection:
        """Get database connection."""
        return DatabaseConnection.get_instance().get_connection()

    @staticmethod
    def get_all() -> List[User]:
        """Get all users."""
        conn = UserRepository.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT u.*, GROUP_CONCAT(up.permission) as permissions FROM users u LEFT JOIN user_permissions up ON u.user_id = up.user_id GROUP BY u.id")

        rows = cursor.fetchall()
        conn.close()

        users = []
        for row in rows:
            permissions = []
            if row[8]:
                permissions = row[8].split(",")

            users.append(User(
                id=row[0],
                user_id=row[1] or "",
                username=row[2] or "",
                name=row[3] or "",
                email=row[4] or "",
                role=Role(row[5]) if row[5] else Role.WAREHOUSE_EMPLOYEE,
                permissions=permissions,
                is_active=bool(row[7]) if row[7] is not None else True,
            ))
        return users

    @staticmethod
    def create(user: User) -> User:
        """Create a new user."""
        conn = UserRepository.get_connection()
        cursor = conn.cursor()

        try:
            # Insert user
            cursor.execute(
                """INSERT INTO users (user_id, username, name, email, role, is_active)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    user.user_id,
                    user.username,
                    user.name,
                    user.email,
                    user.role.value,
                    1 if user.is_active else 0,
                ),
            )

            # Insert permissions
            for permission in user.permissions:
                cursor.execute(
                    """INSERT INTO user_permissions (user_id, permission)
                       VALUES (?, ?)""",
                    (user.user_id, permission),
                )

            conn.commit()
            user_id = cursor.lastrowid
            conn.close()

            # Return the created user
            created_user = UserRepository.get_by_user_id(user.user_id)
            if created_user:
                created_user.id = user_id
                return created_user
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

    @staticmethod
    def get_by_user_id(user_id: str) -> User | None:
        """Get user by user_id."""
        conn = UserRepository.get_connection()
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
        if row[8]:
            permissions = row[8].split(",")

        return User(
            id=row[0],
            user_id=row[1] or "",
            username=row[2] or "",
            name=row[3] or "",
            email=row[4] or "",
            role=Role(row[5]) if row[5] else Role.WAREHOUSE_EMPLOYEE,
            permissions=permissions,
            is_active=bool(row[7]) if row[7] is not None else True,
        )

    @staticmethod
    def delete(user_id: str) -> bool:
        """Delete a user and their permissions."""
        conn = UserRepository.get_connection()
        cursor = conn.cursor()

        try:
            # First delete permissions (foreign key constraint)
            cursor.execute("DELETE FROM user_permissions WHERE user_id = ?", (user_id,))
            
            # Then delete the user
            cursor.execute("DELETE FROM users WHERE user_id = ?", (user_id,))
            
            deleted = cursor.rowcount > 0
            conn.commit()
            conn.close()
            
            return deleted
        except sqlite3.Error as e:
            conn.rollback()
            conn.close()
            raise ValueError(f"Failed to delete user: {e}") from e

