"""Simple script to run the Orchestrating Service."""

import uvicorn
from orchestrating_service.config import OrchestratingServiceConfig

if __name__ == "__main__":
    config = OrchestratingServiceConfig.from_env()
    print(f"Starting Orchestrating Service on {config.host}:{config.port}")
    print(f"Logic Service: {config.logic_service_url}")
    print(f"Inventory Service: {config.inventory_service_url}")
    print(f"Notification Service: {config.notification_service_url}")
    print(f"Reports Service: {config.reports_service_url}")
    uvicorn.run(
        "orchestrating_service.main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level="info",
    )

