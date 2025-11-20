"""
Flask application for the Notification microservice.
Provides REST API endpoints for notification management.
Follows microservices architecture: API -> Service -> Repository -> Database
"""

import os
import sys
import sqlite3
from pathlib import Path
from flask import Flask, request, jsonify
from flask_cors import CORS

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from domain.services.notification_service import NotificationService
from domain.repositories.notification_repository import NotificationRepository
from domain.models.notification_model import Notification, NotificationCreate
from datetime import datetime

app = Flask(__name__)
CORS(app)

# Database configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "notifications.db")
SQL_SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "notifications_db.sql")
PORT = int(os.getenv("NOTIFICATIONS_PORT", "8006"))

# Initialize service with repository
repository = NotificationRepository(db_path=DB_PATH)
notification_service = NotificationService(repository=repository)


def init_db():
    """Initialize the database from SQL schema file."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Check if table exists and has correct schema
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='notifications'")
    table_exists = cursor.fetchone() is not None
    
    if table_exists:
        # Check if table has correct columns
        cursor.execute("PRAGMA table_info(notifications)")
        columns = [col[1] for col in cursor.fetchall()]
        expected_columns = ['id', 'notification_id', 'notification_type', 'title', 'body', 'read', 'created_at']
        
        # If schema is wrong (missing expected columns), drop and recreate
        if not all(col in columns for col in expected_columns):
            app.logger.warning("Notifications table has incorrect schema. Recreating...")
            cursor.execute("DROP TABLE IF EXISTS notifications")
            table_exists = False
    
    if not table_exists:
        # Create table from schema
        with open(SQL_SCHEMA_PATH, 'r') as f:
            schema = f.read()
            cursor.executescript(schema)
        app.logger.info(f"Notifications database initialized at {DB_PATH}")
    else:
        # Check if created_at column exists, add it if missing
        cursor.execute("PRAGMA table_info(notifications)")
        columns = [col[1] for col in cursor.fetchall()]
        if 'created_at' not in columns:
            cursor.execute("ALTER TABLE notifications ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            app.logger.info("Added created_at column to notifications table")
    
    conn.commit()
    conn.close()


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "notifications", "port": PORT})


@app.route("/notifications", methods=["GET"])
def get_all_notifications():
    """Get all notifications."""
    try:
        notifications = notification_service.get_notifications()
        return jsonify([notif.model_dump() for notif in notifications]), 200
    except Exception as e:
        app.logger.error(f"Error getting notifications: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/notifications/<int:notification_id>", methods=["GET"])
def get_notification(notification_id):
    """Get a specific notification by ID."""
    try:
        notification = notification_service.get_notification_by_id(notification_id)
        return jsonify(notification.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error getting notification: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/notifications", methods=["POST"])
def create_notification():
    """Create a new notification."""
    try:
        data = request.get_json()
        # Parse created_at if it's a string
        if "created_at" in data and isinstance(data["created_at"], str):
            data["created_at"] = datetime.fromisoformat(data["created_at"])
        elif "created_at" not in data:
            data["created_at"] = None  # Will be set by service
        
        notification_data = NotificationCreate(**data)
        created_notification = notification_service.create_notification(notification_data)
        return jsonify(created_notification.model_dump()), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error creating notification: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/notifications/<int:notification_id>", methods=["PUT"])
def update_notification(notification_id):
    """Update an existing notification."""
    try:
        data = request.get_json()
        notification_data = NotificationCreate(**data)
        updated_notification = notification_service.update_notification(notification_id, notification_data)
        return jsonify(updated_notification.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error updating notification: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/notifications/<int:notification_id>/read", methods=["PATCH"])
def mark_notification_read(notification_id):
    """Mark a notification as read."""
    try:
        success = notification_service.mark_as_read(notification_id)
        if success:
            return jsonify({"message": "Notification marked as read"}), 200
        else:
            return jsonify({"error": "Notification not found"}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error marking notification as read: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/notifications/<int:notification_id>", methods=["DELETE"])
def delete_notification(notification_id):
    """Delete a notification."""
    try:
        success = notification_service.delete_notification(notification_id)
        if success:
            return jsonify({"message": "Notification deleted successfully"}), 200
        else:
            return jsonify({"error": "Notification not found"}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error deleting notification: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/notifications/unread/count", methods=["GET"])
def get_unread_count():
    """Get count of unread notifications."""
    try:
        count = notification_service.get_unread_count()
        return jsonify({"unread_count": count}), 200
    except Exception as e:
        app.logger.error(f"Error getting unread count: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=PORT, debug=True)

