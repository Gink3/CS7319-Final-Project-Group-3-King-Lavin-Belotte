"""Main entry point for the Warehouse Inventory System.

This script initializes and starts all system components:
1. Database initialization
2. Business Logic Layer API server
3. Presentation Layer GUI
"""

import logging
import sys
from pathlib import Path

# Add the selected directory to the path so imports work
selected_dir = Path(__file__).parent
sys.path.insert(0, str(selected_dir))

from core.startup import initialize_system, StartupManager
from presentation import App

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
LOG = logging.getLogger(__name__)


def main() -> int:
    """Main entry point that starts all system components."""
    startup_manager: StartupManager = None

    try:
        # Initialize system (database + Business Logic API)
        LOG.info("Starting Warehouse Inventory System...")
        startup_manager = initialize_system()

        # Wait a moment for API to be fully ready
        import time
        time.sleep(1)

        # Start Presentation Layer GUI
        LOG.info("Starting Presentation Layer...")
        app = App(use_mock_backend=False)
        
        # Ensure cleanup on exit
        def cleanup():
            if startup_manager:
                startup_manager.stop_business_logic_api()
        
        import atexit
        atexit.register(cleanup)
        
        return app.run()
    except KeyboardInterrupt:
        LOG.info("Shutting down...")
        if startup_manager:
            startup_manager.stop_business_logic_api()
        return 0
    except Exception as e:
        LOG.error("Failed to start system: %s", e, exc_info=True)
        if startup_manager:
            startup_manager.stop_business_logic_api()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

