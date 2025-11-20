# data_app/data_app.py

from flask import Flask, request, jsonify
from database import DatabaseManager


def row_to_dict(cursor, row):
    """Convert SQLite row to dict using cursor description."""
    return {cursor.description[i][0]: row[i] for i in range(len(row))}


class DataApp:
    def __init__(self, database_file, schema_file, reinit):
        self.dbm = DatabaseManager(database_file, schema_file, reinit)
        self.app = Flask(__name__)
        self._register_general_routes()
        self._register_products_routes()


    def _register_general_routes(self):
        TABLES = ["products", "events", "orders", "auth"]

        @self.app.route("/<table>/<int:row_id>", methods=["GET"])
        def get_record(table, row_id):
            if table not in TABLES:
                return {"error": "Unknown table"}, 400

            sql = f"SELECT * FROM {table} WHERE id = ?"
            cur = self.dbm.conn.cursor()
            row = cur.execute(sql, (row_id,)).fetchone()

            if not row:
                return {"error": "Not found"}, 404

            return jsonify(row_to_dict(cur, row))

        @self.app.route("/<table>", methods=["POST"])
        def create_record(table):
            if table not in TABLES:
                return {"error": "Unknown table"}, 400

            data = request.json
            keys = ", ".join(data.keys())
            placeholders = ", ".join("?" for _ in data)

            sql = f"INSERT INTO {table} ({keys}) VALUES ({placeholders})"

            try:
                cur = self.dbm.conn.cursor()
                cur.execute(sql, tuple(data.values()))
                self.dbm.conn.commit()
                return {"status": "created", "id": cur.lastrowid}, 201
            except Exception as e:
                return {"error": str(e)}, 400

        @self.app.route("/<table>/<int:row_id>", methods=["DELETE"])
        def delete_record(table, row_id):
            if table not in TABLES:
                return {"error": "Unknown table"}, 400

            sql = f"DELETE FROM {table} WHERE id = ?"
            cur = self.dbm.conn.cursor()
            cur.execute(sql, (row_id,))
            self.dbm.conn.commit()

            if cur.rowcount == 0:
                return {"error": "Not found"}, 404

            return {"status": "deleted"}

        
        @self.app.route("/<table>/<int:row_id>", methods=["PUT"])
        def update_record(table, row_id):
            if table not in TABLES:
                return {"error": "Unknown table"}, 400
            if table == "events":
                return {"error": "Events cannot be edited"}, 403

            data = request.json

            assignments = ", ".join(f"{k}=?" for k in data.keys())
            sql = f"UPDATE {table} SET {assignments} WHERE id = ?"

            cur = self.dbm.conn.cursor()
            cur.execute(sql, tuple(data.values()) + (row_id,))
            self.dbm.conn.commit()

            if cur.rowcount == 0:
                return {"error": "Not found"}, 404

            return {"status": "updated"}

    def _register_products_routes(self):

        # Update product price
        @self.app.route("/products/<int:sku>/price", methods=["PUT"])
        def update_price(sku):
            data = request.json
            if "unit_price" not in data:
                return {"error": "Missing unit_price"}, 400

            sql = "UPDATE products SET unit_price = ? WHERE sku = ?"
            cur = self.dbm.conn.cursor()
            cur.execute(sql, (data["unit_price"], sku))
            self.dbm.conn.commit()

            if cur.rowcount == 0:
                return {"error": "SKU not found"}, 404

            return {"status": "updated"}

        
        @self.app.route("/products/<int:sku>/loc", methods=["PUT"])
        def update_location(sku):
            data = request.json
            if "loc" not in data:
                return {"error": "Missing loc"}, 400

            sql = "UPDATE products SET loc = ? WHERE sku = ?"
            cur = self.dbm.conn.cursor()
            cur.execute(sql, (data["loc"], sku))
            self.dbm.conn.commit()

            if cur.rowcount == 0:
                return {"error": "SKU not found"}, 404

            return {"status": "updated"}

        
        @self.app.route("/products/<int:sku>/amt", methods=["PUT"])
        def update_amt(sku):
            data = request.json
            if "amt" not in data:
                return {"error": "Missing amt"}, 400

            sql = "UPDATE products SET amt = ? WHERE sku = ?"
            cur = self.dbm.conn.cursor()
            cur.execute(sql, (data["amt"], sku))
            self.dbm.conn.commit()

            if cur.rowcount == 0:
                return {"error": "SKU not found"}, 404

            return {"status": "updated"}


    def start(self):
        self.app.run(host="0.0.0.0", port=5000, debug=True)
