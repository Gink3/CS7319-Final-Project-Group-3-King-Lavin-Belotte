"""Authentication service with business logic - Login APIs and Roles Management."""

from typing import List, Optional

from ..repositories.auth_repository import AuthRepository
from ..models.auth_model import User, UserCreate, Role, LoginRequest, LoginResponse


class AuthService:
    """Service for authentication business logic - Login APIs and Roles Management."""

    def __init__(self, repository: Optional[AuthRepository] = None):
        """Initialize service with repository."""
        self.repository = repository or AuthRepository()

    def get_users(self) -> List[User]:
        """Get all users."""
        return self.repository.get_all()

    def get_user_by_id(self, user_id: int) -> User:
        """Get user by database ID."""
        user = self.repository.get_by_id(user_id)
        if not user:
            raise ValueError(f"User with ID '{user_id}' not found")
        return user

    def get_user_by_user_id(self, user_id: str) -> User:
        """Get user by user_id."""
        user = self.repository.get_by_user_id(user_id)
        if not user:
            raise ValueError(f"User with user_id '{user_id}' not found")
        return user

    def get_user_by_username(self, username: str) -> User:
        """Get user by username."""
        user = self.repository.get_by_username(username)
        if not user:
            raise ValueError(f"User with username '{username}' not found")
        return user

    def create_user(self, user_data: UserCreate) -> User:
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

        return self.repository.create(user)

    def update_user(self, user_id: str, user_data: UserCreate) -> User:
        """Update an existing user."""
        # Business logic: Validate user exists
        existing = self.repository.get_by_user_id(user_id)
        if not existing:
            raise ValueError(f"User with user_id '{user_id}' not found")

        # Business logic: Validate required fields
        if not user_data.username:
            raise ValueError("Username is required")

        # Business logic: Validate role
        try:
            role = Role(user_data.role)
        except ValueError:
            role = existing.role  # Keep existing role if invalid

        user = User(
            id=existing.id,
            user_id=user_id,
            username=user_data.username,
            name=user_data.name,
            email=user_data.email,
            role=role,
            permissions=user_data.permissions,
            is_active=user_data.is_active,
        )

        updated = self.repository.update(user_id, user)
        if not updated:
            raise ValueError(f"Failed to update user with user_id '{user_id}'")

        return updated

    def delete_user(self, user_id: str) -> bool:
        """Delete a user."""
        # Business logic: Validate user exists
        existing = self.repository.get_by_user_id(user_id)
        if not existing:
            raise ValueError(f"User with user_id '{user_id}' not found")

        return self.repository.delete(user_id)

    def login(self, login_request: LoginRequest) -> LoginResponse:
        """Authenticate user login - Login APIs."""
        # Business logic: Validate username exists
        user = self.repository.get_by_username(login_request.username)
        if not user:
            raise ValueError("Invalid username or password")

        # Business logic: Check if user is active
        if not user.is_active:
            raise ValueError("User account is inactive")

        # Business logic: In production, verify password hash here
        # For now, we'll just return success if user exists and is active
        # In a real implementation, you would:
        # 1. Hash the password with bcrypt/argon2
        # 2. Compare with stored hash
        # 3. Generate JWT token

        return LoginResponse(
            user=user,
            token=None,  # Would be JWT token in production
            success=True,
        )

    def get_user_roles(self) -> List[str]:
        """Get all available roles - Roles Management."""
        return [role.value for role in Role]

