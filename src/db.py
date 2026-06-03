import os
import sqlite3
import sys
from contextlib import contextmanager

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if getattr(sys, "frozen", False):
    EXE_DIR = os.path.dirname(sys.executable)
else:
    EXE_DIR = BASE_DIR

DATA_DIR = os.path.join(EXE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "app.db")


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA foreign_keys = ON")

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT NOT NULL CHECK(role IN ('guest','client','manager','admin')),
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS pickup_points (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            address TEXT
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE,
            name TEXT NOT NULL,
            description TEXT,
            unit TEXT,
            supplier TEXT,
            manufacturer TEXT,
            category TEXT,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            image_file TEXT,
            discount_percent REAL NOT NULL DEFAULT 0
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            pickup_point_id INTEGER,
            status TEXT DEFAULT 'new',
            order_date TEXT,
            delivery_date TEXT,
            pickup_code TEXT,
            client_name TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL,
            FOREIGN KEY(pickup_point_id) REFERENCES pickup_points(id)
        )
        """
    )

    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL DEFAULT 0,
            FOREIGN KEY(order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
        )
        """
    )

    for stmt in (
        "ALTER TABLE users ADD COLUMN full_name TEXT",
        "ALTER TABLE products ADD COLUMN unit TEXT",
        "ALTER TABLE products ADD COLUMN supplier TEXT",
        "ALTER TABLE products ADD COLUMN manufacturer TEXT",
        "ALTER TABLE products ADD COLUMN category TEXT",
        "ALTER TABLE orders ADD COLUMN order_date TEXT",
        "ALTER TABLE orders ADD COLUMN delivery_date TEXT",
        "ALTER TABLE orders ADD COLUMN pickup_code TEXT",
        "ALTER TABLE orders ADD COLUMN client_name TEXT",
    ):
        try:
            conn.execute(stmt)
        except sqlite3.OperationalError:
            pass

    conn.commit()


def get_connection() -> sqlite3.Connection:
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    ensure_schema(conn)
    return conn


@contextmanager
def db_conn():
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()
