import os
import sys
import sqlite3


class DatabaseManager:
    def __init__(self, database_file, schema_file, force_reinit=False):
        self.database_file = database_file
        self.schema_file = schema_file

        if force_reinit:
            self._force_reinitialize()
        else:
            self._initialize_if_needed()


    def _force_reinitialize(self):
        if os.path.exists(self.database_file):
            print(f"[DB] Removing existing database: {self.database_file}")
            os.remove(self.database_file)

        print("[DB] Force reinitializing database...")
        self._initialize_database()


    def _initialize_if_needed(self):
        if not os.path.exists(self.database_file):
            print("[DB] Database not found. Initializing...")
            self._initialize_database()
        else:
            print("[DB] Existing database found. Skipping initialization.")


    def _initialize_database(self):
        schema_sql = self._load_schema()

        conn = sqlite3.connect(self.database_file)
        cursor = conn.cursor()

        try:
            cursor.executescript(schema_sql)
            conn.commit()
            print("[DB] Schema created successfully.")
        except sqlite3.Error as e:
            print(f"[DB] Error creating schema: {e}")
        finally:
            conn.close()


    def _load_schema(self):
        with open(self.schema_file, "r", encoding="utf-8") as f:
            return f.read()


    def get_connection(self):
        return sqlite3.connect(self.database_file)


if __name__ == "__main__":
  script_path = os.path.abspath(__file__)
  script_directory = os.path.dirname(script_path)

  dbm = DatabaseManager(os.path.join(script_directory,'database.db'), 
                        os.path.join(script_directory,'db_schema.sql'),
                        force_reinit=True
                        )
  dbm.get_connection()