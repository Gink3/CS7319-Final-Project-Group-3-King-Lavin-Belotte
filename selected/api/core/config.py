"""Configuration for Business Logic Layer."""

import os
from dataclasses import dataclass


@dataclass
class BusinessLogicConfig:
    """Configuration settings for the Business Logic Layer."""

    # Server settings
    host: str = "0.0.0.0"
    port: int = 9000
    debug: bool = False

    # Database settings
    database_path: str = None
    schema_path: str = None

    # Business rules
    low_stock_threshold: int = 10
    reorder_point_multiplier: float = 1.5

    @classmethod
    def from_env(cls) -> "BusinessLogicConfig":
        """Load configuration from environment variables."""
        return cls(
            host=os.getenv("HOST", "0.0.0.0"),
            port=int(os.getenv("PORT", "9000")),
            debug=os.getenv("DEBUG", "false").lower() == "true",
            low_stock_threshold=int(os.getenv("LOW_STOCK_THRESHOLD", "10")),
            reorder_point_multiplier=float(os.getenv("REORDER_POINT_MULTIPLIER", "1.5")),
        )

