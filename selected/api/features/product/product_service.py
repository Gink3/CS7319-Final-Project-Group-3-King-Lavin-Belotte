"""Product service with business logic."""

from typing import List, Optional

from .product_repository import ProductRepository
from .product_model import Product, ProductCreate, ProductUpdate


class ProductService:
    """Service for product business logic."""

    @staticmethod
    def get_products(include_inactive: bool = False) -> List[Product]:
        """Get all products."""
        return ProductRepository.get_all(include_inactive=include_inactive)

    @staticmethod
    def get_product_by_sku(sku: str) -> Optional[Product]:
        """Get product by SKU."""
        return ProductRepository.get_by_sku(sku)

    @staticmethod
    def create_product(product_data: ProductCreate) -> Product:
        """Create a new product with validation."""
        # Business logic: Validate SKU uniqueness
        existing = ProductRepository.get_by_sku(product_data.sku)
        if existing:
            raise ValueError(f"Product with SKU '{product_data.sku}' already exists")

        # Business logic: Validate required fields
        if not product_data.name:
            raise ValueError("Product name is required")

        if product_data.unit_price < 0:
            raise ValueError("Unit price cannot be negative")

        product = Product(**product_data.model_dump())
        return ProductRepository.create(product)

    @staticmethod
    def update_product(sku: str, product_data: ProductUpdate) -> Optional[Product]:
        """Update an existing product."""
        # Trim whitespace to handle URL encoding issues
        sku_trimmed = sku.strip()
        existing = ProductRepository.get_by_sku(sku_trimmed)
        if not existing:
            return None

        # Apply updates
        update_dict = product_data.model_dump(exclude_unset=True)
        for key, value in update_dict.items():
            setattr(existing, key, value)

        # Business logic: Validate unit price if updated
        if "unit_price" in update_dict and existing.unit_price < 0:
            raise ValueError("Unit price cannot be negative")

        return ProductRepository.update(sku_trimmed, existing)

    @staticmethod
    def archive_product(sku: str) -> bool:
        """Archive/deactivate a product."""
        # Trim whitespace to handle URL encoding issues
        sku_trimmed = sku.strip()
        existing = ProductRepository.get_by_sku(sku_trimmed)
        if not existing:
            return False

        return ProductRepository.archive(sku_trimmed)
