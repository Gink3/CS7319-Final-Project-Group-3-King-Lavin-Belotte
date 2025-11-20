"""HTTP clients for communicating with backend microservices."""

import asyncio
import logging
from typing import Any, Optional
from functools import wraps

import httpx

LOG = logging.getLogger(__name__)


class ServiceClientError(Exception):
    """Raised when a service client operation fails."""

    def __init__(self, message: str, service_name: str, status_code: Optional[int] = None):
        super().__init__(message)
        self.service_name = service_name
        self.status_code = status_code


def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """Decorator to retry failed service calls."""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries - 1:
                        wait_time = delay * (2 ** attempt)  # Exponential backoff
                        LOG.warning(
                            f"Attempt {attempt + 1}/{max_retries} failed for {func.__name__}: {e}. Retrying in {wait_time}s..."
                        )
                        await asyncio.sleep(wait_time)
                    else:
                        LOG.error(f"All {max_retries} attempts failed for {func.__name__}")
            raise last_exception
        return wrapper
    return decorator


class BaseServiceClient:
    """Base HTTP client for communicating with microservices."""

    def __init__(self, base_url: str, service_name: str, timeout: float = 10.0, max_retries: int = 3):
        self.base_url = base_url.rstrip("/")
        self.service_name = service_name
        self.timeout = timeout
        self.max_retries = max_retries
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
        retry: bool = True,
    ) -> Any:
        """Make an HTTP request to the service."""
        url = f"{self.base_url}{path}"
        LOG.debug(f"Sending {method} request to {self.service_name}: {url}")

        last_exception = None
        for attempt in range(self.max_retries if retry else 1):
            try:
                response = await self.client.request(
                    method=method,
                    url=url,
                    params=params,
                    json=json,
                )
                response.raise_for_status()
                return response.json() if response.content else {}
            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                error_text = e.response.text
                LOG.error(
                    f"{method} {url} failed with status {status_code}: {error_text}"
                )
                if status_code >= 500 and retry and attempt < self.max_retries - 1:
                    wait_time = 1.0 * (2 ** attempt)
                    LOG.warning(f"Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                    continue
                raise ServiceClientError(
                    f"{method} {url} failed: {error_text}",
                    self.service_name,
                    status_code=status_code,
                ) from e
            except httpx.RequestError as e:
                LOG.error(f"Request to {url} failed: {str(e)}")
                if retry and attempt < self.max_retries - 1:
                    wait_time = 1.0 * (2 ** attempt)
                    await asyncio.sleep(wait_time)
                    continue
                raise ServiceClientError(
                    f"Request failed: {str(e)}",
                    self.service_name,
                ) from e

        raise last_exception


class LogicServiceClient(BaseServiceClient):
    """Client for the Logic Service."""

    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3):
        super().__init__(base_url, "Logic Service", timeout, max_retries)

    async def get_products(self, include_inactive: bool = False) -> list[dict]:
        """Get all products."""
        return await self._request(
            "GET",
            "/products",
            params={"include_inactive": str(include_inactive).lower()} if include_inactive else None,
        )

    async def create_product(self, product_data: dict) -> dict:
        """Create a new product."""
        return await self._request("POST", "/products", json=product_data)

    async def update_product(self, sku: str, product_data: dict) -> dict:
        """Update a product."""
        return await self._request("PUT", f"/products/{sku}", json=product_data)

    async def delete_product(self, sku: str) -> None:
        """Archive a product."""
        await self._request("DELETE", f"/products/{sku}")


class InventoryServiceClient(BaseServiceClient):
    """Client for the Inventory Service."""

    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3):
        super().__init__(base_url, "Inventory Service", timeout, max_retries)

    async def get_inventory(self) -> list[dict]:
        """Get all inventory items."""
        return await self._request("GET", "/inventory")

    async def adjust_inventory(self, adjustment_data: dict) -> dict:
        """Adjust inventory quantity."""
        return await self._request("POST", "/inventory/adjust", json=adjustment_data)

    async def create_inventory_item(self, item_data: dict) -> dict:
        """Create a new inventory item."""
        return await self._request("POST", "/inventory", json=item_data)

    async def delete_inventory_item(self, item_id: int) -> None:
        """Delete an inventory item."""
        return await self._request("DELETE", f"/inventory/{item_id}")

    async def get_stock_alerts(self) -> list[dict]:
        """Get stock alerts."""
        return await self._request("GET", "/inventory/alerts")


class OrderServiceClient(BaseServiceClient):
    """Client for the Order Service (via Logic Service)."""

    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3):
        super().__init__(base_url, "Order Service", timeout, max_retries)

    async def get_orders(self, order_type: Optional[str] = None) -> list[dict]:
        """Get all orders."""
        params = {"order_type": order_type} if order_type else None
        return await self._request("GET", "/orders", params=params)

    async def create_order(self, order_data: dict) -> dict:
        """Create a new order."""
        return await self._request("POST", "/orders", json=order_data)

    async def update_order_status(self, order_id: str, status: str) -> dict:
        """Update order status."""
        return await self._request("PATCH", f"/orders/{order_id}", json={"status": status})


class NotificationServiceClient(BaseServiceClient):
    """Client for the Notification Service."""

    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3):
        super().__init__(base_url, "Notification Service", timeout, max_retries)

    async def get_notifications(self) -> list[dict]:
        """Get all notifications."""
        return await self._request("GET", "/notifications")


class ReportsServiceClient(BaseServiceClient):
    """Client for the Reports Service."""

    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3):
        super().__init__(base_url, "Reports Service", timeout, max_retries)

    async def get_dashboard_metrics(self) -> dict:
        """Get dashboard metrics."""
        return await self._request("GET", "/reports/dashboard")

    async def get_floor_map(self) -> dict:
        """Get warehouse floor map."""
        return await self._request("GET", "/warehouse/floor-map")


class UserServiceClient(BaseServiceClient):
    """Client for the User Service (via Logic Service)."""

    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3):
        super().__init__(base_url, "User Service", timeout, max_retries)

    async def get_users(self) -> list[dict]:
        """Get all users."""
        return await self._request("GET", "/users")


class AuthServiceClient(BaseServiceClient):
    """Client for the Authentication Service."""

    def __init__(self, base_url: str, timeout: float = 10.0, max_retries: int = 3):
        super().__init__(base_url, "Auth Service", timeout, max_retries)

    async def get_users(self) -> list[dict]:
        """Get all users."""
        return await self._request("GET", "/users")

    async def get_user(self, user_id: str) -> dict:
        """Get user by user_id."""
        return await self._request("GET", f"/users/{user_id}")

    async def get_user_by_username(self, username: str) -> dict:
        """Get user by username."""
        return await self._request("GET", f"/users/username/{username}")

    async def create_user(self, user_data: dict) -> dict:
        """Create a new user."""
        return await self._request("POST", "/users", json=user_data)

    async def update_user(self, user_id: str, user_data: dict) -> dict:
        """Update an existing user."""
        return await self._request("PUT", f"/users/{user_id}", json=user_data)

    async def delete_user(self, user_id: str) -> None:
        """Delete a user."""
        return await self._request("DELETE", f"/users/{user_id}")

    async def login(self, login_data: dict) -> dict:
        """Authenticate user login."""
        return await self._request("POST", "/login", json=login_data)

    async def get_roles(self) -> dict:
        """Get all available roles."""
        return await self._request("GET", "/roles")


# Import asyncio for sleep
import asyncio

