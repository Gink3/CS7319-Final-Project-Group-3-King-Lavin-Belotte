"""Run script for Business Logic Layer."""

import sys
from pathlib import Path

# Add selected directory to path
selected_dir = Path(__file__).parent.parent
if str(selected_dir) not in sys.path:
    sys.path.insert(0, str(selected_dir))

import uvicorn
from api.core.config import BusinessLogicConfig

if __name__ == "__main__":
    config = BusinessLogicConfig.from_env()
    print(f"Starting Business Logic Layer on {config.host}:{config.port}")
    uvicorn.run(
        "main:app",
        host=config.host,
        port=config.port,
        reload=config.debug,
        log_level="info",
    )

