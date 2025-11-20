"""
Startup script to launch all services for the Warehouse Inventory System.

This script starts:
1. All microservices (Inventory, Notifications, Reporting, Auth)
2. Orchestrating Service
3. Presentation Service

Usage:
    python start_all_services.py

Press Ctrl+C to stop all services.
"""

import os
import sys
import subprocess
import time
import signal
from pathlib import Path

# Simple color codes for terminal output
class Colors:
    RED = '\033[91m'
    YELLOW = '\033[93m'
    RESET = '\033[0m'

# Get the directory where this script is located
SCRIPT_DIR = Path(__file__).parent.absolute()
REPO_DIR = SCRIPT_DIR / "domain" / "repositories"
ORCHESTRATING_DIR = SCRIPT_DIR / "orchestrating_service"
PRESENTATION_DIR = SCRIPT_DIR / "presentation_service"

processes = []


def signal_handler(sig, frame):
    """Handle Ctrl+C to gracefully stop all services."""
    print("\n\nStopping all services...")
    for proc_info in processes:
        try:
            print(f"Stopping {proc_info['name']}...")
            proc_info["process"].terminate()
            proc_info["process"].wait(timeout=5)
        except subprocess.TimeoutExpired:
            print(f"Force killing {proc_info['name']}...")
            proc_info["process"].kill()
        except Exception as e:
            print(f"Error stopping {proc_info['name']}: {e}")
    print("All services stopped.")
    sys.exit(0)


def start_microservices():
    """Start all Flask microservices."""
    print("Starting microservices...")
    subprocess.Popen(
        [sys.executable, str(REPO_DIR / "start_all_apps.py")],
        cwd=str(REPO_DIR)
    )
    time.sleep(2)  # Give microservices time to start


def start_orchestrating_service():
    """Start the Orchestrating Service."""
    print("Starting Orchestrating Service on port 8002...")
    # Run from parent directory so relative imports work
    # Use full module path: orchestrating_service.main:app
    if sys.platform == "win32":
        # Windows: show output in current console
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "orchestrating_service.main:app", "--host", "0.0.0.0", "--port", "8002"],
            cwd=str(SCRIPT_DIR)  # Run from unselected directory, not orchestrating_service
        )
    else:
        # Unix/Linux/Mac: show output
        process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "orchestrating_service.main:app", "--host", "0.0.0.0", "--port", "8002"],
            cwd=str(SCRIPT_DIR),  # Run from unselected directory, not orchestrating_service
            stdout=sys.stdout,
            stderr=sys.stderr
        )
    processes.append({
        "name": "Orchestrating Service",
        "process": process,
        "port": 8002
    })
    time.sleep(3)  # Give it more time to start and show any errors


def start_presentation_service():
    """Start the Presentation Service."""
    print("Starting Presentation Service on port 8000...")
    # Don't redirect output so we can see errors
    if sys.platform == "win32":
        # Windows: show output in current console
        process = subprocess.Popen(
            [sys.executable, "app.py"],
            cwd=str(PRESENTATION_DIR)
        )
    else:
        # Unix/Linux/Mac: show output
        process = subprocess.Popen(
            [sys.executable, "app.py"],
            cwd=str(PRESENTATION_DIR),
            stdout=sys.stdout,
            stderr=sys.stderr
        )
    processes.append({
        "name": "Presentation Service",
        "process": process,
        "port": 8000
    })
    time.sleep(2)


def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import fastapi
        import uvicorn
        import flask
        return True
    except ImportError as e:
        print(f"\n{Colors.RED}ERROR: Missing required dependency: {e}{Colors.RESET}")
        print(f"{Colors.YELLOW}Please install dependencies with: pip install -r requirements.txt{Colors.RESET}\n")
        return False


def main():
    """Main function to start all services."""
    # Check dependencies first
    if not check_dependencies():
        sys.exit(1)
    
    # Register signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)
    
    print("=" * 60)
    print("Warehouse Inventory System - Starting All Services")
    print("=" * 60)
    print()
    
    # Start services in order
    start_microservices()
    start_orchestrating_service()
    start_presentation_service()
    
    print()
    print("=" * 60)
    print("All services started!")
    print("=" * 60)
    print()
    print("Services running:")
    print("  - Microservices: http://localhost:8005-8008")
    print("  - Orchestrating Service: http://localhost:8002")
    print("  - Presentation Service: http://localhost:8000")
    print()
    print("Open your browser to: http://localhost:8000")
    print()
    print("Press Ctrl+C to stop all services...")
    print()
    
    # Keep script running
    try:
        while True:
            time.sleep(1)
            # Check if any process has died
            for proc_info in processes:
                if proc_info["process"].poll() is not None:
                    print(f"WARNING: {proc_info['name']} has stopped!")
    except KeyboardInterrupt:
        signal_handler(None, None)


if __name__ == "__main__":
    main()

