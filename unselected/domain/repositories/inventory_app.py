"""
Flask application for the Inventory microservice.
Provides REST API endpoints for inventory management.
Follows microservices architecture: API -> Service -> Repository -> Database
"""

import os
import sys
import sqlite3
import requests
from pathlib import Path
from flask import Flask, request, jsonify
from flask_cors import CORS

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from domain.services.inventory_service import InventoryService
from domain.repositories.inventory_repository import InventoryRepository
from domain.models.inventory_model import InventoryItem, InventoryAdjustment, StockAlert
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Database configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "inventory.db")
SQL_SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "inventory_db.sql")
PORT = int(os.getenv("INVENTORY_PORT", "8005"))

# Initialize service with repository
repository = InventoryRepository(db_path=DB_PATH)
inventory_service = InventoryService(repository=repository)


def init_db():
    """Initialize the database from SQL schema file."""
    if not os.path.exists(DB_PATH):
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Read and execute schema
        with open(SQL_SCHEMA_PATH, 'r') as f:
            schema = f.read()
            cursor.executescript(schema)
        
        conn.commit()
        conn.close()
        app.logger.info(f"Inventory database initialized at {DB_PATH}")


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "inventory", "port": PORT})


@app.route("/inventory", methods=["GET"])
def get_all_inventory():
    """Get all inventory items."""
    try:
        items = inventory_service.get_inventory()
        return jsonify([item.model_dump() for item in items]), 200
    except Exception as e:
        app.logger.error(f"Error getting inventory: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/inventory/<int:item_id>", methods=["GET"])
def get_inventory_item(item_id):
    """Get a specific inventory item by ID."""
    try:
        item = inventory_service.get_inventory_by_id(item_id)
        return jsonify(item.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error getting inventory item: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/inventory/sku/<sku>", methods=["GET"])
def get_inventory_by_sku(sku):
    """Get inventory item by SKU."""
    try:
        item = inventory_service.get_inventory_by_sku(sku)
        return jsonify(item.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error getting inventory by SKU: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/inventory", methods=["POST"])
def create_inventory_item():
    """Create a new inventory item."""
    try:
        data = request.get_json()
        item = InventoryItem(**data)
        created_item = inventory_service.create_inventory_item(item)
        
        # Create notification for new inventory item
        try:
            notification_url = os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8006")
            notification_data = {
                "notification_type": "inventory",
                "title": f"New Inventory Item: {created_item.product_name}",
                "body": f"SKU {created_item.sku} has been added to inventory with initial quantity: {created_item.amt}",
                "read": False
            }
            requests.post(
                f"{notification_url}/notifications",
                json=notification_data,
                timeout=2
            )
        except Exception as notif_error:
            # Log but don't fail the inventory creation if notification fails
            app.logger.warning(f"Failed to create notification: {notif_error}")
        
        return jsonify(created_item.model_dump()), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error creating inventory item: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/inventory/<int:item_id>", methods=["PUT"])
def update_inventory_item(item_id):
    """Update an existing inventory item."""
    try:
        data = request.get_json()
        item = InventoryItem(**data)
        updated_item = inventory_service.update_inventory_item(item_id, item)
        return jsonify(updated_item.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error updating inventory item: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/inventory/<int:item_id>", methods=["DELETE"])
def delete_inventory_item(item_id):
    """Delete an inventory item."""
    try:
        # Get item details before deletion for notification
        item = inventory_service.get_inventory_by_id(item_id)
        sku = item.sku
        product_name = item.product_name
        
        success = inventory_service.delete_inventory_item(item_id)
        if success:
            # Create notification for deleted inventory item
            try:
                notification_url = os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8006")
                notification_data = {
                    "notification_type": "inventory",
                    "title": f"Inventory Item Removed: {product_name}",
                    "body": f"SKU {sku} ({product_name}) has been removed from inventory",
                    "read": False
                }
                requests.post(
                    f"{notification_url}/notifications",
                    json=notification_data,
                    timeout=2
                )
            except Exception as notif_error:
                # Log but don't fail the deletion if notification fails
                app.logger.warning(f"Failed to create notification: {notif_error}")
            
            return jsonify({"message": "Item deleted successfully"}), 200
        else:
            return jsonify({"error": "Item not found"}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error deleting inventory item: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/inventory/adjust", methods=["POST"])
def adjust_inventory():
    """Adjust inventory quantity."""
    try:
        data = request.get_json()
        # Parse performed_at if it's a string
        if "performed_at" in data and isinstance(data["performed_at"], str):
            data["performed_at"] = datetime.fromisoformat(data["performed_at"])
        elif "performed_at" not in data:
            data["performed_at"] = datetime.now()
        
        adjustment = InventoryAdjustment(**data)
        updated_item = inventory_service.adjust_inventory(adjustment)
        return jsonify(updated_item.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error adjusting inventory: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/inventory/alerts", methods=["GET"])
def get_stock_alerts():
    """Get stock alerts."""
    try:
        threshold = request.args.get("threshold", 10, type=int)
        alerts = inventory_service.get_stock_alerts(threshold=threshold)
        return jsonify([alert.model_dump() for alert in alerts]), 200
    except Exception as e:
        app.logger.error(f"Error getting stock alerts: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=PORT, debug=True)

