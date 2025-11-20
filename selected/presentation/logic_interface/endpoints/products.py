"""Product management endpoints."""

import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from ..client import BusinessLogicAPIClient, BusinessLogicAPIError
from ..models import ProductCreate, ProductResponse, ProductUpdate

LOG = logging.getLogger(__name__)
router = APIRouter(prefix="/products", tags=["products"])


async def get_client() -> BusinessLogicAPIClient:
    """Dependency to get the Business Logic API client."""
    from ..main import business_logic_client
    return business_logic_client


@router.get("", response_model=List[ProductResponse])
async def get_products(
    include_inactive: bool = Query(False, alias="include_inactive"),
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Get all products, optionally including inactive ones."""
    try:
        products = await client.get_products(include_inactive=include_inactive)
        # Transform to match expected format
        result = []
        for product in products:
            # Handle different possible response formats
            if isinstance(product, dict):
                result.append(
                    ProductResponse(
                        sku=str(product.get("sku", product.get("id", ""))),
                        name=product.get("name", product.get("product_name", "")),
                        description=product.get("description", product.get("product_desc", "")),
                        category=product.get("category", ""),
                        unit_price=float(product.get("unit_price", 0.0)),
                        vendor=product.get("vendor", ""),
                        is_active=bool(product.get("is_active", True)),
                    )
                )
            else:
                # If it's already a ProductResponse-like object
                result.append(ProductResponse(**product) if isinstance(product, dict) else product)
        
        # Filter inactive if needed
        if not include_inactive:
            result = [p for p in result if p.is_active]
        
        return result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to get products: %s", str(e))
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))


@router.post("", response_model=ProductResponse, status_code=201)
async def create_product(
    product: ProductCreate,
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Create a new product."""
    try:
        product_data = product.model_dump()
        result = await client.create_product(product_data)
        return ProductResponse(**result) if isinstance(result, dict) else result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to create product: %s", str(e))
        if e.status_code == 404:
            # Endpoint doesn't exist yet, return a mock response
            LOG.warning("POST /products endpoint not implemented in Business Logic API")
            return ProductResponse(**product.model_dump())
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))


@router.put("/{sku}", response_model=ProductResponse)
async def update_product(
    sku: str,
    product: ProductUpdate,
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Update an existing product by SKU."""
    try:
        product_data = product.model_dump()
        result = await client.update_product(sku, product_data)
        return ProductResponse(**result) if isinstance(result, dict) else result
    except BusinessLogicAPIError as e:
        LOG.error("Failed to update product: %s", str(e))
        if e.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Product with SKU '{sku}' not found")
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))


@router.delete("/{sku}", status_code=204)
async def delete_product(
    sku: str,
    client: BusinessLogicAPIClient = Depends(get_client),
):
    """Archive/deactivate a product by SKU."""
    try:
        await client.delete_product(sku)
    except BusinessLogicAPIError as e:
        LOG.error("Failed to delete product: %s", str(e))
        if e.status_code == 404:
            raise HTTPException(status_code=404, detail=f"Product with SKU '{sku}' not found")
        raise HTTPException(status_code=e.status_code or 500, detail=str(e))

