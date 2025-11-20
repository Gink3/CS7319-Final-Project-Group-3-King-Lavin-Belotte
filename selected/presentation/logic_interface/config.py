"""Configuration for the Logic Interface Layer."""

import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class LogicInterfaceConfig:
    """Configuration settings for the Logic Interface service."""

    # Server settings
    host: str = "0.0.0.0"
    port: int = 9001
    debug: bool = False

    # Business Logic API settings
    business_logic_api_url: str = os.getenv(
        "BUSINESS_LOGIC_API_URL", "http://localhost:9000"
    )
    request_timeout: float = 10.0

    # CORS settings
    cors_origins: list[str] = None

    def __post_init__(self):
        if self.cors_origins is None:
            self.cors_origins = ["*"]  # Allow all origins in development

    @classmethod
    def from_env(cls) -> "LogicInterfaceConfig":
        """Load configuration from environment variables."""
        return cls(
            host=os.getenv("HOST", "0.0.0.0"),
            port=int(os.getenv("PORT", "9001")),
            debug=os.getenv("DEBUG", "false").lower() == "true",
            business_logic_api_url=os.getenv(
                "BUSINESS_LOGIC_API_URL", "http://localhost:9000"
            ),
            request_timeout=float(os.getenv("REQUEST_TIMEOUT", "10.0")),
            cors_origins=os.getenv("CORS_ORIGINS", "*").split(",")
            if os.getenv("CORS_ORIGINS")
            else None,
        )

