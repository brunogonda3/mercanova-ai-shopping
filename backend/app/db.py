"""Acceso a la base SQLite: conexión, esquema y transacciones.

Se usa sqlite3 de la librería estándar: la base es un solo archivo, persiste
entre reinicios (volumen de Docker) y no requiere un servidor extra.
"""
import sqlite3
from contextlib import contextmanager

from app.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    product_id TEXT PRIMARY KEY,
    sku TEXT, name TEXT NOT NULL, brand TEXT, category TEXT, subcategory TEXT,
    short_description TEXT, description TEXT,
    recommended_for TEXT, not_recommended_for TEXT,
    key_features TEXT, tags TEXT, color TEXT,
    weight_kg REAL, warranty_months INTEGER, return_days INTEGER,
    rating REAL, review_count INTEGER, launch_date TEXT,
    active INTEGER NOT NULL DEFAULT 1, image_url TEXT
);
CREATE TABLE IF NOT EXISTS specifications (
    product_id TEXT NOT NULL REFERENCES products(product_id),
    attribute_group TEXT, attribute_name TEXT, value_text TEXT,
    value_number REAL, unit TEXT
);
CREATE TABLE IF NOT EXISTS prices (
    product_id TEXT PRIMARY KEY REFERENCES products(product_id),
    currency TEXT, list_price REAL, current_price REAL NOT NULL,
    discount_percent INTEGER, price_updated_at TEXT
);
CREATE TABLE IF NOT EXISTS warehouses (
    warehouse_id TEXT PRIMARY KEY, warehouse_name TEXT, city TEXT,
    department TEXT, pickup_enabled INTEGER, shipping_enabled INTEGER
);
CREATE TABLE IF NOT EXISTS inventory (
    product_id TEXT NOT NULL REFERENCES products(product_id),
    warehouse_id TEXT NOT NULL REFERENCES warehouses(warehouse_id),
    on_hand_qty INTEGER NOT NULL, reserved_qty INTEGER NOT NULL,
    available_qty INTEGER NOT NULL CHECK (available_qty >= 0),
    updated_at TEXT,
    PRIMARY KEY (product_id, warehouse_id)
);
CREATE TABLE IF NOT EXISTS relations (
    product_id TEXT NOT NULL, related_product_id TEXT NOT NULL,
    relation_type TEXT, strength REAL
);
CREATE TABLE IF NOT EXISTS carts (
    cart_id TEXT PRIMARY KEY, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cart_items (
    cart_id TEXT NOT NULL REFERENCES carts(cart_id),
    product_id TEXT NOT NULL REFERENCES products(product_id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (cart_id, product_id)
);
CREATE TABLE IF NOT EXISTS checkout_sessions (
    token TEXT PRIMARY KEY, cart_id TEXT NOT NULL,
    customer_json TEXT NOT NULL, total REAL NOT NULL,
    created_at TEXT NOT NULL, expires_at TEXT NOT NULL,
    used INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY, cart_id TEXT,
    customer_name TEXT NOT NULL, customer_email TEXT NOT NULL,
    delivery_method TEXT NOT NULL, address TEXT,
    total REAL NOT NULL, currency TEXT NOT NULL DEFAULT 'USD',
    status TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS order_items (
    order_id TEXT NOT NULL REFERENCES orders(order_id),
    product_id TEXT NOT NULL, product_name TEXT NOT NULL,
    unit_price REAL NOT NULL, quantity INTEGER NOT NULL, line_total REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS chat_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL, role TEXT NOT NULL, content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_specs_product ON specifications(product_id);
CREATE INDEX IF NOT EXISTS idx_rel_product ON relations(product_id);
CREATE INDEX IF NOT EXISTS idx_chat_session ON chat_messages(session_id);
"""


def connect(db_path: str | None = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or settings.db_path, timeout=10,
                           isolation_level=None, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


@contextmanager
def transaction(conn: sqlite3.Connection):
    """Agrupa varias escrituras: o se aplican todas o ninguna (estado consistente)."""
    try:
        conn.execute("BEGIN IMMEDIATE")
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
