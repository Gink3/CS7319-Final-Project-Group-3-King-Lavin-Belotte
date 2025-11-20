"""
Flask application for the Authentication microservice.
Provides REST API endpoints for authentication and user management.
Follows microservices architecture: API -> Service -> Repository -> Database
"""

import os
import sys
import sqlite3
from pathlib import Path
from flask import Flask, request, jsonify
from flask_cors import CORS

# Optional import for notifications
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from domain.services.auth_service import AuthService
from domain.repositories.auth_repository import AuthRepository
from domain.models.auth_model import User, UserCreate, LoginRequest, LoginResponse

app = Flask(__name__)
CORS(app)

# Database configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "auth.db")
SQL_SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "auth_db.sql")
PORT = int(os.getenv("AUTH_PORT", "8008"))


def init_db():
    """Initialize the database from SQL schema file, or migrate if necessary."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    table_exists = False
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if cursor.fetchone():
        table_exists = True

    if table_exists:
        # Check current columns
        cursor.execute("PRAGMA table_info(users)")
        columns = [col[1] for col in cursor.fetchall()]
        expected_columns = ["id", "user_id", "username", "name", "email", "role", "is_active", "created_at", "updated_at"]

        # If schema is wrong (missing expected columns), drop and recreate
        if not all(col in columns for col in expected_columns):
            app.logger.warning("Users table has incorrect schema. Recreating...")
            cursor.execute("DROP TABLE IF EXISTS users")
            cursor.execute("DROP TABLE IF EXISTS user_permissions")
            cursor.execute("DROP TABLE IF EXISTS login_sessions")
            table_exists = False
    
    if not table_exists:
        # Create tables from schema
        if not os.path.exists(SQL_SCHEMA_PATH):
            app.logger.error(f"SQL schema file not found: {SQL_SCHEMA_PATH}")
            raise FileNotFoundError(f"SQL schema file not found: {SQL_SCHEMA_PATH}")
        with open(SQL_SCHEMA_PATH, 'r') as f:
            schema = f.read()
            cursor.executescript(schema)
        app.logger.info(f"Auth database initialized at {DB_PATH}")
    else:
        # Check if created_at/updated_at columns exist, add if missing
        cursor.execute("PRAGMA table_info(users)")
        columns = [col[1] for col in cursor.fetchall()]
        if 'created_at' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            app.logger.info("Added created_at column to users table")
        if 'updated_at' not in columns:
            cursor.execute("ALTER TABLE users ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
            app.logger.info("Added updated_at column to users table")
    
    conn.commit()
    conn.close()


# Initialize service with repository
repository = AuthRepository(db_path=DB_PATH)
auth_service = AuthService(repository=repository)


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "auth", "port": PORT})


@app.route("/users", methods=["GET"])
def get_all_users():
    """Get all users."""
    try:
        users = auth_service.get_users()
        return jsonify([user.model_dump() for user in users]), 200
    except Exception as e:
        app.logger.error(f"Error getting users: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/users/<user_id>", methods=["GET"])
def get_user(user_id):
    """Get a specific user by user_id."""
    try:
        user = auth_service.get_user_by_user_id(user_id)
        return jsonify(user.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error getting user: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/users/username/<username>", methods=["GET"])
def get_user_by_username(username):
    """Get user by username."""
    try:
        user = auth_service.get_user_by_username(username)
        return jsonify(user.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error getting user by username: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/users", methods=["POST"])
def create_user():
    """Create a new user."""
    try:
        data = request.get_json()
        user_data = UserCreate(**data)
        created_user = auth_service.create_user(user_data)
        
        # Create notification for new user
        if REQUESTS_AVAILABLE:
            try:
                notification_url = os.getenv("NOTIFICATION_SERVICE_URL", "http://localhost:8006")
                notification_data = {
                    "notification_type": "system",
                    "title": f"New User Added: {created_user.username}",
                    "body": f"User {created_user.username} ({created_user.name or created_user.user_id}) has been added to the system with role: {created_user.role.value}",
                    "read": False
                }
                requests.post(
                    f"{notification_url}/notifications",
                    json=notification_data,
                    timeout=2
                )
            except Exception as notif_error:
                # Log but don't fail the user creation if notification fails
                app.logger.warning(f"Failed to create notification: {notif_error}")
        else:
            app.logger.warning("requests module not available, skipping notification")
        
        return jsonify(created_user.model_dump()), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error creating user: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/users/<user_id>", methods=["PUT"])
def update_user(user_id):
    """Update an existing user."""
    try:
        data = request.get_json()
        user_data = UserCreate(**data)
        updated_user = auth_service.update_user(user_id, user_data)
        return jsonify(updated_user.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error updating user: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/users/<user_id>", methods=["DELETE"])
def delete_user(user_id):
    """Delete a user."""
    try:
        success = auth_service.delete_user(user_id)
        if success:
            return jsonify({"message": "User deleted successfully"}), 200
        else:
            return jsonify({"error": "User not found"}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error deleting user: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/login", methods=["POST"])
def login():
    """Authenticate user login."""
    try:
        data = request.get_json()
        login_request = LoginRequest(**data)
        login_response = auth_service.login(login_request)
        return jsonify(login_response.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e), "success": False}), 401
    except Exception as e:
        app.logger.error(f"Error during login: {e}")
        return jsonify({"error": str(e), "success": False}), 500


@app.route("/roles", methods=["GET"])
def get_roles():
    """Get all available roles."""
    try:
        roles = auth_service.get_user_roles()
        return jsonify({"roles": roles}), 200
    except Exception as e:
        app.logger.error(f"Error getting roles: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    try:
        print(f"Starting Auth Service on port {PORT}...")
        print(f"Database path: {DB_PATH}")
        print(f"Schema path: {SQL_SCHEMA_PATH}")
        
        # Initialize database
        init_db()
        print("Database initialized successfully")
        
        # Start Flask app
        print(f"Auth Service starting on http://0.0.0.0:{PORT}")
        app.run(host="0.0.0.0", port=PORT, debug=True)
    except Exception as e:
        print(f"ERROR: Failed to start Auth Service: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

