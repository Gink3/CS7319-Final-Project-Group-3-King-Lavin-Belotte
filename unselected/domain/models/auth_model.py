"""Authentication models for the microservices architecture."""

from pydantic import BaseModel
from typing import List, Optional
from enum import Enum


class Role(str, Enum):
    """User role enumeration."""

    WAREHOUSE_EMPLOYEE = "warehouse_employee"
    MANAGER = "manager"
    ADMIN = "admin"
    ACCOUNTANT = "accountant"


class User(BaseModel):
    """User model."""

    id: Optional[int] = None
    user_id: str
    username: str
    name: str = ""
    email: str = ""
    role: Role = Role.WAREHOUSE_EMPLOYEE
    permissions: List[str] = []
    is_active: bool = True

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    """User creation model."""

    user_id: str
    username: str
    name: str = ""
    email: str = ""
    role: str = "warehouse_employee"
    permissions: List[str] = []
    is_active: bool = True


class LoginRequest(BaseModel):
    """Login request model."""

    username: str
    password: str  # In production, this would be hashed


class LoginResponse(BaseModel):
    """Login response model."""

    user: User
    token: Optional[str] = None  # JWT token in production
    success: bool = True

