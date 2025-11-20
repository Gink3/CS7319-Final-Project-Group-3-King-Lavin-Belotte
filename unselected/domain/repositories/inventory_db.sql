CREATE TABLE inventory (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  product_name TEXT NOT NULL UNIQUE,
  sku INTEGER UNIQUE,
  product_desc TEXT,
  category TEXT,
  unit_price REAL,
  vendor TEXT,
  is_active BOOLEAN,
  loc TEXT,
  amt INTEGER
);

