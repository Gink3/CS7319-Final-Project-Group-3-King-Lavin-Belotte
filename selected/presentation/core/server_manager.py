"""Manages the Logic Interface server lifecycle."""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Optional

import uvicorn

from ..logic_interface.config import LogicInterfaceConfig
from ..logic_interface.main import create_app

LOG = logging.getLogger(__name__)


class LogicInterfaceServer:
    """Manages the lifecycle of the Logic Interface FastAPI server."""

    def __init__(self, config: Optional[LogicInterfaceConfig] = None):
        self.config = config or LogicInterfaceConfig.from_env()
        self.server_thread: Optional[threading.Thread] = None
        self.server: Optional[uvicorn.Server] = None
        self._loop: Optional[asyncio.AbstractEventLoop] = None

    def start(self) -> str:
        """Start the server in a background thread and return the base URL."""
        if self.server_thread is not None and self.server_thread.is_alive():
            LOG.warning("Logic Interface server is already running")
            return f"http://localhost:{self.config.port}"

        # Create the FastAPI app
        app = create_app(self.config)

        # Create uvicorn config
        config_obj = uvicorn.Config(
            app=app,
            host=self.config.host,
            port=self.config.port,
            log_level="info",
            loop="asyncio",
        )

        # Create server
        self.server = uvicorn.Server(config_obj)

        # Start server in background thread
        def run_server():
            try:
                # Create a new event loop for this thread
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                self._loop = loop
                loop.run_until_complete(self.server.serve())
            except Exception as e:
                LOG.error("Error running Logic Interface server: %s", e)
            finally:
                if self._loop:
                    self._loop.close()

        self.server_thread = threading.Thread(target=run_server, daemon=True)
        self.server_thread.start()

        # Wait a moment for server to start
        import time

        time.sleep(0.5)

        base_url = f"http://localhost:{self.config.port}"
        LOG.info("Logic Interface server started at %s", base_url)
        return base_url

    def stop(self):
        """Stop the server."""
        if self.server is not None:
            try:
                # Signal the server to stop
                self.server.should_exit = True
                
                # If we have a loop, try to stop it gracefully
                if self._loop and self._loop.is_running():
                    # Schedule a task to stop the server
                    def stop_server():
                        if self.server:
                            self.server.should_exit = True
                    self._loop.call_soon_threadsafe(stop_server)
                
                if self.server_thread is not None:
                    self.server_thread.join(timeout=2.0)
                LOG.info("Logic Interface server stopped")
            except Exception as e:
                LOG.error("Error stopping Logic Interface server: %s", e)

    def is_running(self) -> bool:
        """Check if the server is running."""
        return self.server_thread is not None and self.server_thread.is_alive()

