"""Simple script to run the Logic Interface Layer service."""

import uvicorn
from .config import LogicInterfaceConfig

if __name__ == "__main__":
    config = LogicInterfaceConfig.from_env()
    print(f"Starting Logic Interface Layer on {config.host}:{config.port}")
    print(f"Business Logic API: {config.business_logic_api_url}")
    uvicorn.run(
        "presentation.logic_interface.main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level="info",
    )

