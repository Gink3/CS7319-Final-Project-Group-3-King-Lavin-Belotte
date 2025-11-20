"""Startup manager for initializing all system components."""

import logging
import os
import sys
import threading
import time
from pathlib import Path
from typing import Optional

# Ensure selected directory is in path for imports
_selected_dir = Path(__file__).parent.parent
if str(_selected_dir) not in sys.path:
    sys.path.insert(0, str(_selected_dir))

LOG = logging.getLogger(__name__)


class StartupManager:
    """Manages startup of all system components."""

    def __init__(self):
        self._api_server_thread: Optional[threading.Thread] = None
        self._api_server = None

    def initialize_database(self) -> None:
        """Initialize the database if needed."""
        try:
            # Import here to avoid circular dependencies
            sys.path.insert(0, str(Path(__file__).parent.parent))
            from data.database import DatabaseManager

            # Get paths relative to the selected directory
            script_path = Path(__file__).parent.parent
            db_path = script_path / "data" / "database" / "database.db"
            schema_path = script_path / "data" / "database" / "db_schema.sql"

            LOG.info("Initializing database...")
            # Check if we should force reinit (via environment variable)
            force_reinit = os.getenv("FORCE_DB_REINIT", "false").lower() == "true"
            db_manager = DatabaseManager(
                database_file=str(db_path),
                schema_file=str(schema_path),
                force_reinit=force_reinit,
            )
            LOG.info("Database initialized successfully")
        except Exception as e:
            LOG.error("Failed to initialize database: %s", e)
            raise

    def start_business_logic_api(self) -> str:
        """Start the Business Logic Layer API server in a background thread."""
        try:
            import uvicorn
            
            # Add selected directory to path for proper imports
            selected_dir = Path(__file__).parent.parent
            if str(selected_dir) not in sys.path:
                sys.path.insert(0, str(selected_dir))
            
            # Import from api module
            from api.core.config import BusinessLogicConfig
            from api.main import app as api_app

            config = BusinessLogicConfig.from_env()
            base_url = f"http://localhost:{config.port}"
            
            # Create uvicorn config
            uvicorn_config = uvicorn.Config(
                app=api_app,
                host=config.host,
                port=config.port,
                log_level="info",
                loop="asyncio",
            )

            # Create server
            self._api_server = uvicorn.Server(uvicorn_config)

            # Start server in background thread
            def run_server():
                try:
                    import asyncio
                    # Ensure selected directory is in path
                    selected_dir = Path(__file__).parent.parent
                    if str(selected_dir) not in sys.path:
                        sys.path.insert(0, str(selected_dir))
                    
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    loop.run_until_complete(self._api_server.serve())
                except Exception as e:
                    LOG.error("Error running Business Logic API server: %s", e)

            self._api_server_thread = threading.Thread(target=run_server, daemon=True)
            self._api_server_thread.start()

            # Wait for server to start
            import requests
            max_retries = 10
            for i in range(max_retries):
                try:
                    response = requests.get(f"{base_url}/health", timeout=1)
                    if response.status_code == 200:
                        LOG.info("Business Logic API server started at %s", base_url)
                        return base_url
                except:
                    time.sleep(0.5)

            LOG.warning("Business Logic API server may not be ready yet")
            return base_url
        except Exception as e:
            LOG.error("Failed to start Business Logic API server: %s", e)
            raise

    def stop_business_logic_api(self) -> None:
        """Stop the Business Logic API server."""
        if self._api_server is not None:
            try:
                self._api_server.should_exit = True
                if self._api_server_thread is not None:
                    self._api_server_thread.join(timeout=2.0)
                LOG.info("Business Logic API server stopped")
            except Exception as e:
                LOG.error("Error stopping Business Logic API server: %s", e)


def initialize_system() -> StartupManager:
    """Initialize the entire system."""
    manager = StartupManager()

    # Step 1: Initialize database
    manager.initialize_database()

    # Step 2: Start Business Logic API server
    api_url = manager.start_business_logic_api()

    LOG.info("System initialization complete")
    LOG.info("Business Logic API: %s", api_url)

    return manager

