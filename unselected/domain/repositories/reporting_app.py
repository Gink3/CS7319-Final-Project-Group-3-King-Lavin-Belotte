"""
Flask application for the Reporting microservice.
Provides REST API endpoints for reporting and analytics.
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

from domain.services.reporting_service import ReportingService
from domain.repositories.reporting_repository import ReportingRepository
from domain.models.reporting_model import DashboardMetrics, FloorMap, Zone

app = Flask(__name__)
CORS(app)

# Database configuration
DB_PATH = os.path.join(os.path.dirname(__file__), "reporting.db")
SQL_SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "reporting_db.sql")
PORT = int(os.getenv("REPORTING_PORT", "8007"))

# Initialize service with repository
repository = ReportingRepository(db_path=DB_PATH)
reporting_service = ReportingService(repository=repository)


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
        app.logger.info(f"Reporting database initialized at {DB_PATH}")


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "reporting", "port": PORT})


@app.route("/reports/dashboard", methods=["GET"])
def get_dashboard_metrics():
    """Get dashboard metrics."""
    try:
        metrics = reporting_service.get_dashboard_metrics()
        return jsonify(metrics), 200
    except Exception as e:
        app.logger.error(f"Error getting dashboard metrics: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/warehouse/floor-map", methods=["GET"])
def get_floor_map():
    """Get warehouse floor map."""
    try:
        floor_map = reporting_service.get_floor_map()
        return jsonify(floor_map.model_dump()), 200
    except Exception as e:
        app.logger.error(f"Error getting floor map: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/warehouse/zones", methods=["GET"])
def get_all_zones():
    """Get all warehouse zones."""
    try:
        floor_map = reporting_service.get_floor_map()
        return jsonify([zone.model_dump() for zone in floor_map.zones]), 200
    except Exception as e:
        app.logger.error(f"Error getting zones: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/warehouse/zones/<zone_id>", methods=["GET"])
def get_zone(zone_id):
    """Get a specific zone by zone_id."""
    try:
        zone = reporting_service.get_zone_by_id(zone_id)
        return jsonify(zone.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error getting zone: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/warehouse/zones", methods=["POST"])
def create_zone():
    """Create a new warehouse zone."""
    try:
        data = request.get_json()
        zone = Zone(**data)
        created_zone = reporting_service.create_zone(zone)
        return jsonify(created_zone.model_dump()), 201
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error creating zone: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/warehouse/zones/<zone_id>", methods=["PUT"])
def update_zone(zone_id):
    """Update an existing warehouse zone."""
    try:
        data = request.get_json()
        zone = Zone(**data)
        updated_zone = reporting_service.update_zone(zone_id, zone)
        return jsonify(updated_zone.model_dump()), 200
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(f"Error updating zone: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/warehouse/zones/<zone_id>", methods=["DELETE"])
def delete_zone(zone_id):
    """Delete a warehouse zone."""
    try:
        success = reporting_service.delete_zone(zone_id)
        if success:
            return jsonify({"message": "Zone deleted successfully"}), 200
        else:
            return jsonify({"error": "Zone not found"}), 404
    except ValueError as e:
        return jsonify({"error": str(e)}), 404
    except Exception as e:
        app.logger.error(f"Error deleting zone: {e}")
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=PORT, debug=True)

