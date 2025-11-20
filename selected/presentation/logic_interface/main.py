"""Main FastAPI application for the Logic Interface Layer."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import LogicInterfaceConfig
from .client import BusinessLogicAPIClient
from .endpoints import (
    inventory,
    notifications,
    orders,
    products,
    reports,
    users,
    warehouse,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
LOG = logging.getLogger(__name__)

# Global client instance
business_logic_client: BusinessLogicAPIClient = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifespan - startup and shutdown."""
    global business_logic_client
    
    # Startup
    config = app.state.config
    business_logic_client = BusinessLogicAPIClient(
        base_url=config.business_logic_api_url,
        timeout=config.request_timeout,
    )
    LOG.info(
        "Logic Interface Layer started. Business Logic API: %s",
        config.business_logic_api_url,
    )
    
    yield
    
    # Shutdown
    if business_logic_client:
        await business_logic_client.close()
    LOG.info("Logic Interface Layer shut down.")


def create_app(config: LogicInterfaceConfig = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    if config is None:
        config = LogicInterfaceConfig.from_env()
    
    app = FastAPI(
        title="Logic Interface Layer",
        description="Middleware between Presentation and Business Logic layers",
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
    
    # Register routers
    app.include_router(products.router)
    app.include_router(inventory.router)
    app.include_router(orders.router)
    app.include_router(users.router)
    app.include_router(notifications.router)
    app.include_router(reports.router)
    app.include_router(warehouse.router)
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "service": "logic-interface-layer",
            "business_logic_api": config.business_logic_api_url,
        }
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    
    config = LogicInterfaceConfig.from_env()
    uvicorn.run(
        "presentation.logic_interface.main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
    )

