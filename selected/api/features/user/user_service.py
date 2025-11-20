"""User service with business logic."""

from typing import List

from .user_repository import UserRepository
from .user_model import User, UserCreate, Role


class UserService:
    """Service for user business logic."""

    @staticmethod
    def get_users() -> List[User]:
        """Get all users."""
        return UserRepository.get_all()

    @staticmethod
    def create_user(user_data: UserCreate) -> User:
        """Create a new user."""
        # Business logic: Validate required fields
        if not user_data.user_id:
            raise ValueError("User ID is required")
        if not user_data.username:
            raise ValueError("Username is required")

        # Business logic: Validate role
        try:
            role = Role(user_data.role)
        except ValueError:
            raise ValueError(f"Invalid role: {user_data.role}")

        # Convert to User model
        user = User(
            user_id=user_data.user_id,
            username=user_data.username,
            name=user_data.name,
            email=user_data.email,
            role=role,
            permissions=user_data.permissions,
            is_active=user_data.is_active,
        )

        return UserRepository.create(user)

    @staticmethod
    def delete_user(user_id: str) -> bool:
        """Delete a user."""
        # Business logic: Validate user exists
        existing_user = UserRepository.get_by_user_id(user_id)
        if not existing_user:
            raise ValueError(f"User with ID '{user_id}' not found")

        return UserRepository.delete(user_id)

