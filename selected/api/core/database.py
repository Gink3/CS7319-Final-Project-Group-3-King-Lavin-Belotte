"""Database connection management for Business Logic Layer."""

import os
import sqlite3
import sys
from pathlib import Path
from typing import Optional

# Add parent directory to path for imports
selected_dir = Path(__file__).parent.parent.parent
if str(selected_dir) not in sys.path:
    sys.path.insert(0, str(selected_dir))

from data.database.database_manager import DatabaseManager


class DatabaseConnection:
    """Manages database connections for the Business Logic Layer."""

    _instance: Optional["DatabaseConnection"] = None
    _db_manager: Optional[DatabaseManager] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._db_manager is None:
            # Get the database path relative to the data layer
            script_path = Path(__file__).parent.parent.parent
            db_path = script_path / "data" / "database" / "database.db"
            schema_path = script_path / "data" / "database" / "db_schema.sql"

            self._db_manager = DatabaseManager(
                database_file=str(db_path),
                schema_file=str(schema_path),
                force_reinit=False,
            )

    def get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        return self._db_manager.get_connection()

    @classmethod
    def get_instance(cls) -> "DatabaseConnection":
        """Get the singleton instance."""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

