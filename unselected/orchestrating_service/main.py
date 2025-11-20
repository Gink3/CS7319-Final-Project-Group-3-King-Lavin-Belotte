"""Main FastAPI application for the Orchestrating Service."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import OrchestratingServiceConfig
from .clients import (
    LogicServiceClient,
    InventoryServiceClient,
    OrderServiceClient,
    NotificationServiceClient,
    ReportsServiceClient,
    UserServiceClient,
    AuthServiceClient,
)
from .orchestrator import Orchestrator
from .endpoints import router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
LOG = logging.getLogger(__name__)

# Global orchestrator instance
orchestrator: Orchestrator = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    global orchestrator
    
    # Startup
    config = app.state.config
    
    # Initialize service clients
    logic_client = LogicServiceClient(
        base_url=config.logic_service_url,
        timeout=config.request_timeout,
        max_retries=config.max_retries,
    )
    inventory_client = InventoryServiceClient(
        base_url=config.inventory_service_url,
        timeout=config.request_timeout,
        max_retries=config.max_retries,
    )
    order_client = OrderServiceClient(
        base_url=config.logic_service_url,  # Orders via Logic Service
        timeout=config.request_timeout,
        max_retries=config.max_retries,
    )
    notification_client = NotificationServiceClient(
        base_url=config.notification_service_url,
        timeout=config.request_timeout,
        max_retries=config.max_retries,
    )
    reports_client = ReportsServiceClient(
        base_url=config.reports_service_url,
        timeout=config.request_timeout,
        max_retries=config.max_retries,
    )
    user_client = UserServiceClient(
        base_url=config.logic_service_url,  # Users via Logic Service
        timeout=config.request_timeout,
        max_retries=config.max_retries,
    )
    auth_client = AuthServiceClient(
        base_url=config.auth_service_url,
        timeout=config.request_timeout,
        max_retries=config.max_retries,
    )
    
    # Initialize orchestrator
    orchestrator = Orchestrator(
        logic_client=logic_client,
        inventory_client=inventory_client,
        order_client=order_client,
        notification_client=notification_client,
        reports_client=reports_client,
        user_client=user_client,
        auth_client=auth_client,
    )
    
    LOG.info("Orchestrating Service started")
    LOG.info(f"  Logic Service: {config.logic_service_url}")
    LOG.info(f"  Inventory Service: {config.inventory_service_url}")
    LOG.info(f"  Notification Service: {config.notification_service_url}")
    LOG.info(f"  Reports Service: {config.reports_service_url}")
    LOG.info(f"  Auth Service: {config.auth_service_url}")
    
    yield
    
    # Shutdown
    await logic_client.close()
    await inventory_client.close()
    await order_client.close()
    await notification_client.close()
    await reports_client.close()
    await user_client.close()
    await auth_client.close()
    await auth_client.close()
    
    LOG.info("Orchestrating Service shut down.")


def create_app(config: OrchestratingServiceConfig = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    if config is None:
        config = OrchestratingServiceConfig.from_env()
    
    app = FastAPI(
        title="Orchestrating Service",
        description="Orchestrates calls to multiple microservices",
        version="1.0.0",
        lifespan=lifespan,
    )
    
    # Store config in app state
    app.state.config = config
    
    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Register router
    app.include_router(router)
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "orchestrating-service",
            "version": "1.0.0",
            "services": {
                "logic_service": config.logic_service_url,
                "inventory_service": config.inventory_service_url,
                "notification_service": config.notification_service_url,
                "reports_service": config.reports_service_url,
                "auth_service": config.auth_service_url,
            },
        }
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    config = OrchestratingServiceConfig.from_env()
    uvicorn.run(
        "orchestrating_service.main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
    )

