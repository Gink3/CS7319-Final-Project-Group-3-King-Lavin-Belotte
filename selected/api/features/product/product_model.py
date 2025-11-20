"""Product model for Business Logic Layer."""

from pydantic import BaseModel
from typing import Optional


class Product(BaseModel):
    """Product model matching Presentation Layer expectations."""

    id: Optional[int] = None
    sku: str
    name: str
    description: str = ""
    category: str = ""
    unit_price: float = 0.0
    vendor: str = ""
    is_active: bool = True

    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    """Product creation model."""

    sku: str
    name: str
    description: str = ""
    category: str = ""
    unit_price: float = 0.0
    vendor: str = ""
    is_active: bool = True


class ProductUpdate(BaseModel):
    """Product update model."""

    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    unit_price: Optional[float] = None
    vendor: Optional[str] = None
    is_active: Optional[bool] = None
