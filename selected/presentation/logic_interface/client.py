"""HTTP client for communicating with the Business Logic API layer."""

import logging
from typing import Any, Optional

import httpx

LOG = logging.getLogger(__name__)


class BusinessLogicAPIError(Exception):
    """Raised when the Business Logic API returns an error."""

    def __init__(self, message: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.status_code = status_code


class BusinessLogicAPIClient:
    """HTTP client for the Business Logic API."""

    def __init__(self, base_url: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.client = httpx.AsyncClient(timeout=timeout)

    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        params: Optional[dict] = None,
        json: Optional[dict] = None,
    ) -> Any:
        """Make an HTTP request to the Business Logic API."""
        url = f"{self.base_url}{path}"
        LOG.debug("Sending %s request to %s", method, url)

        try:
            response = await self.client.request(
                method=method,
                url=url,
                params=params,
                json=json,
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code
            error_text = e.response.text
            LOG.error(
                "%s %s failed with status %d: %s", method, url, status_code, error_text
            )
            raise BusinessLogicAPIError(
                f"{method} {url} failed: {error_text}", status_code=status_code
            ) from e
        except httpx.RequestError as e:
            LOG.error("Request to %s failed: %s", url, str(e))
            raise BusinessLogicAPIError(f"Request failed: {str(e)}") from e

    # Product endpoints
    async def get_products(self, include_inactive: bool = False) -> list[dict]:
        """Get all products."""
        params = {"include_inactive": str(include_inactive).lower()} if include_inactive else None
        try:
            return await self._request("GET", "/products", params=params)
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                # Endpoint might not exist yet, return empty list
                LOG.warning("GET /products endpoint not found, returning empty list")
                return []
            raise

    async def get_product_by_id(self, product_id: int) -> Optional[dict]:
        """Get a product by ID."""
        try:
            return await self._request("GET", f"/products/{product_id}")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                return None
            raise

    async def create_product(self, product_data: dict) -> dict:
        """Create a new product."""
        return await self._request("POST", "/products", json=product_data)

    async def update_product(self, sku: str, product_data: dict) -> dict:
        """Update a product by SKU."""
        return await self._request("PUT", f"/products/{sku}", json=product_data)

    async def delete_product(self, sku: str) -> None:
        """Delete/archive a product by SKU."""
        await self._request("DELETE", f"/products/{sku}")

    # Inventory endpoints (may not exist in Business Logic API yet)
    async def get_inventory(self) -> list[dict]:
        """Get all inventory items."""
        try:
            return await self._request("GET", "/inventory")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /inventory endpoint not found, returning empty list")
                return []
            raise

    async def adjust_inventory(self, adjustment_data: dict) -> dict:
        """Adjust inventory quantity."""
        return await self._request("POST", "/inventory/adjust", json=adjustment_data)

    async def get_stock_alerts(self) -> list[dict]:
        """Get stock alerts."""
        try:
            return await self._request("GET", "/inventory/alerts")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /inventory/alerts endpoint not found, returning empty list")
                return []
            raise

    # Order endpoints
    async def get_orders(self, order_type: Optional[str] = None) -> list[dict]:
        """Get all orders."""
        params = {"order_type": order_type} if order_type else None
        try:
            return await self._request("GET", "/orders", params=params)
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /orders endpoint not found, returning empty list")
                return []
            raise

    async def create_order(self, order_data: dict) -> dict:
        """Create a new order."""
        return await self._request("POST", "/orders", json=order_data)

    async def update_order_status(self, order_id: str, status: str) -> dict:
        """Update order status."""
        return await self._request("PATCH", f"/orders/{order_id}", json={"status": status})

    # User endpoints
    async def get_users(self) -> list[dict]:
        """Get all users."""
        try:
            return await self._request("GET", "/users")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /users endpoint not found, returning empty list")
                return []
            raise

    # Notification endpoints
    async def get_notifications(self) -> list[dict]:
        """Get all notifications."""
        try:
            return await self._request("GET", "/notifications")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /notifications endpoint not found, returning empty list")
                return []
            raise

    # Reports endpoints
    async def get_dashboard_metrics(self) -> dict:
        """Get dashboard metrics."""
        try:
            return await self._request("GET", "/reports/dashboard")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /reports/dashboard endpoint not found, returning empty dict")
                return {}
            raise

    async def get_floor_map(self) -> dict:
        """Get warehouse floor map."""
        try:
            return await self._request("GET", "/warehouse/floor-map")
        except BusinessLogicAPIError as e:
            if e.status_code == 404:
                LOG.warning("GET /warehouse/floor-map endpoint not found, returning empty dict")
                return {"zones": []}
            raise

