"""Configuration for the Orchestrating Service."""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class OrchestratingServiceConfig:
    """Configuration settings for the Orchestrating Service."""

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8002
    debug: bool = False

    # Backend service URLs
    logic_service_url: str = os.getenv("LOGIC_SERVICE_URL", "http://localhost:8003")
    data_service_url: str = os.getenv("DATA_SERVICE_URL", "http://localhost:8004")
    inventory_service_url: str = os.getenv("INVENTORY_SERVICE_URL", "http://localhost:8005")
    notification_service_url: str = os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8006")
    reports_service_url: str = os.getenv("REPORTS_SERVICE_URL", "http://localhost:8007")
    auth_service_url: str = os.getenv("AUTH_SERVICE_URL", "http://localhost:8008")

    # Request settings
    request_timeout: float = 10.0
    max_retries: int = 3

    # CORS settings
    cors_origins: list[str] = None

    def __post_init__(self):
        if self.cors_origins is None:
            self.cors_origins = ["*"]  # Allow all origins in development

    @classmethod
    def from_env(cls) -> "OrchestratingServiceConfig":
        """Load configuration from environment variables."""
        return cls(
            host=os.getenv("ORCHESTRATING_HOST", "0.0.0.0"),
            port=int(os.getenv("ORCHESTRATING_PORT", "8002")),
            debug=os.getenv("ORCHESTRATING_DEBUG", "false").lower() == "true",
            logic_service_url=os.getenv("LOGIC_SERVICE_URL", "http://localhost:8003"),
            data_service_url=os.getenv("DATA_SERVICE_URL", "http://localhost:8004"),
            inventory_service_url=os.getenv("INVENTORY_SERVICE_URL", "http://localhost:8005"),
            notification_service_url=os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8006"),
            reports_service_url=os.getenv("REPORTS_SERVICE_URL", "http://localhost:8007"),
            auth_service_url=os.getenv("AUTH_SERVICE_URL", "http://localhost:8008"),
            request_timeout=float(os.getenv("REQUEST_TIMEOUT", "10.0")),
            max_retries=int(os.getenv("MAX_RETRIES", "3")),
            cors_origins=os.getenv("CORS_ORIGINS", "*").split(",")
            if os.getenv("CORS_ORIGINS")
            else None,
        )

