-- Warehouse zones for floor map
CREATE TABLE IF NOT EXISTS warehouse_zones (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  zone_id TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  location TEXT,
  capacity INTEGER DEFAULT 0,
  current_occupancy INTEGER DEFAULT 0,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Products in zones
CREATE TABLE IF NOT EXISTS zone_products (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  zone_id TEXT NOT NULL,
  sku TEXT NOT NULL,
  FOREIGN KEY (zone_id) REFERENCES warehouse_zones(zone_id),
  UNIQUE(zone_id, sku)
);

-- Reporting metrics cache (optional, for performance)
CREATE TABLE IF NOT EXISTS metrics_cache (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  metric_key TEXT NOT NULL UNIQUE,
  metric_value TEXT NOT NULL,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

