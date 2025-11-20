"""
Script to start all Flask database applications simultaneously.
Each app runs in a separate process on different ports.
"""

import os
import sys
import subprocess
import time
from pathlib import Path

# Get the directory where this script is located
SCRIPT_DIR = Path(__file__).parent.absolute()

# App configurations
APPS = [
    {
        "name": "Inventory",
        "script": "inventory_app.py",
        "port": 8005,
        "env": {"INVENTORY_PORT": "8005"}
    },
    {
        "name": "Notifications",
        "script": "notifications_app.py",
        "port": 8006,
        "env": {"NOTIFICATIONS_PORT": "8006"}
    },
    {
        "name": "Reporting",
        "script": "reporting_app.py",
        "port": 8007,
        "env": {"REPORTING_PORT": "8007"}
    },
    {
        "name": "Auth",
        "script": "auth_app.py",
        "port": 8008,
        "env": {"AUTH_PORT": "8008"}
    }
]


def start_apps():
    """Start all Flask applications."""
    processes = []
    
    print("=" * 60)
    print("Starting all Flask database applications...")
    print("=" * 60)
    
    for app_config in APPS:
        script_path = SCRIPT_DIR / app_config["script"]
        
        if not script_path.exists():
            print(f"ERROR: {app_config['script']} not found!")
            continue
        
        # Prepare environment variables
        env = os.environ.copy()
        env.update(app_config["env"])
        
        # Start the Flask app
        try:
            if sys.platform == "win32":
                # Windows: use CREATE_NEW_CONSOLE to show output in separate windows
                process = subprocess.Popen(
                    [sys.executable, str(script_path)],
                    cwd=str(SCRIPT_DIR),
                    env=env,
                    creationflags=subprocess.CREATE_NEW_CONSOLE
                )
            else:
                # Unix/Linux/Mac: run in background
                process = subprocess.Popen(
                    [sys.executable, str(script_path)],
                    cwd=str(SCRIPT_DIR),
                    env=env
                )
            
            processes.append({
                "name": app_config["name"],
                "process": process,
                "port": app_config["port"]
            })
            
            print(f"✓ Started {app_config['name']} app on port {app_config['port']}")
            time.sleep(0.5)  # Small delay between starts
            
        except Exception as e:
            print(f"ERROR: Failed to start {app_config['name']}: {e}")
    
    print("\n" + "=" * 60)
    print("All apps started!")
    print("=" * 60)
    print("\nRunning applications:")
    for proc_info in processes:
        print(f"  - {proc_info['name']}: http://localhost:{proc_info['port']}")
    print("\nPress Ctrl+C to stop all applications...")
    
    try:
        # Wait for all processes
        for proc_info in processes:
            proc_info["process"].wait()
    except KeyboardInterrupt:
        print("\n\nStopping all applications...")
        for proc_info in processes:
            try:
                proc_info["process"].terminate()
                proc_info["process"].wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc_info["process"].kill()
            except Exception as e:
                print(f"Error stopping {proc_info['name']}: {e}")
        print("All applications stopped.")


if __name__ == "__main__":
    start_apps()

