"""Factory for creating Logic Interface services."""

from __future__ import annotations

import logging
from typing import Optional

from .config import LogicInterfaceConfig
from .interfaces import ILogicInterfaceServices
from .services import LogicInterfaceServices

LOG = logging.getLogger(__name__)


def create_services(
    config: Optional[LogicInterfaceConfig] = None,
) -> ILogicInterfaceServices:
    """Create and return Logic Interface services.
    
    Args:
        config: Optional configuration. If not provided, loads from environment.
    
    Returns:
        ILogicInterfaceServices: Container with all service interfaces.
    """
    if config is None:
        config = LogicInterfaceConfig.from_env()
    
    LOG.info(
        "Creating Logic Interface services with Business Logic API: %s",
        config.business_logic_api_url,
    )
    
    services = LogicInterfaceServices(config)
    LOG.info("Logic Interface services created and ready")
    return services

